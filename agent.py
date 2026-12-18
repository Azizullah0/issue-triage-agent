"""GitHub issue triage agent. Usage: python agent.py <owner/repo> <issue_number>"""

import os
import re
import sys
import time

import requests

import prompts
from tools import add_comment, get_issue, search_related_issues

LABELS = ["bug", "enhancement", "question", "documentation", "duplicate", "needs-repro"]
STOPWORDS = set(
    "a an the and or but if is are was were be been to of in on at for with from by this that "
    "it its as not no when what how why can could should would will i we you my our your "
    "have has had do does did using use get got there here just also any some all".split()
)


def load_env() -> None:
    """Load KEY=VALUE lines from .env. Does not override variables already set."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def log(step: str, msg: str) -> None:
    print(f"\n[{step}] {msg}")


def build_query(title: str, body: str) -> str:
    """Turn title + first 200 chars of body into a GitHub search query (max 6 OR'd keywords)."""
    words = re.findall(r"[A-Za-z][A-Za-z0-9_\-]{2,}", f"{title} {body[:200]}")
    keywords = []
    for w in words:
        w = w.lower()
        if w not in STOPWORDS and w not in keywords:
            keywords.append(w)
    return " OR ".join(keywords[:6])


def call_llm(system: str, user: str) -> str | None:
    """Call an OpenAI-compatible chat API (xAI Grok or OpenAI). Returns None if unavailable."""
    if os.environ.get("XAI_API_KEY"):
        url, key = "https://api.x.ai/v1/chat/completions", os.environ["XAI_API_KEY"]
        model = os.environ.get("LLM_MODEL", "grok-3-mini")
    elif os.environ.get("OPENAI_API_KEY"):
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        url, key = f"{base}/chat/completions", os.environ["OPENAI_API_KEY"]
        model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    else:
        print("  -> no XAI_API_KEY / OPENAI_API_KEY set")
        return None
    print(f"  -> LLM request to {model}")
    try:
        r = requests.post(
            url,
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "temperature": 0.2,
            },
            timeout=30,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"  -> LLM error: {e}")
        return None


def guess_label(issue: dict) -> str:
    text = f"{issue['title']} {issue['body'][:500]}".lower()
    if issue["title"].strip().endswith("?") or re.search(r"\bhow (do|can|to)\b", text):
        return "question"
    if re.search(r"\b(docs?|documentation|readme|typo)\b", text):
        return "documentation"
    if re.search(r"\b(error|crash(es)?|bug|fails?|broken|exception|traceback)\b", text):
        return "bug" if len(issue["body"]) > 200 else "needs-repro"
    if re.search(r"\b(feature|support for|allow|would be nice|proposal)\b", text):
        return "enhancement"
    return "needs-repro"


def template_comment(issue: dict, related: list[dict], query: str) -> str:
    """Comment derived from the issue, used when the LLM is unavailable."""
    keywords = ", ".join(f"`{k}`" for k in query.split(" OR ")) if query else "none"
    if related:
        rel = "\n".join(f"- [#{m['number']} {m['title']}]({m['url']})" for m in related)
    else:
        rel = "No related issues found."
    return (
        f"Triage for **{issue['title']}** (opened by @{issue['author']}).\n\n"
        f"Searched this repo for: {keywords}. "
        f"Related issues found: {len(related) or 'none'}.\n{rel}\n\n"
        f"_Automated triage by issue-triage-agent (template mode, LLM unavailable)._\n\n"
        f"Recommended label: {guess_label(issue)}"
    )


def extract_label(text: str) -> str | None:
    m = re.search(r"Recommended label:\s*`?\*{0,2}([a-z\-]+)", text, re.IGNORECASE)
    if m and m.group(1).lower() in LABELS:
        return m.group(1).lower()
    return None


def main() -> None:
    if len(sys.argv) != 3 or "/" not in sys.argv[1] or not sys.argv[2].isdigit():
        sys.exit("Usage: python agent.py <owner/repo> <issue_number>")
    load_env()
    repo, number = sys.argv[1], int(sys.argv[2])
    start = time.time()
    print(f"=== Triage agent: {repo}#{number} ===")

    log("STEP 1", "Read the issue")
    issue = get_issue(repo, number)

    log("STEP 2", "Search for related issues")
    query = build_query(issue["title"], issue["body"])
    related: list[dict] = []
    try:
        if not query:
            raise ValueError("empty search query")
        related = [m for m in search_related_issues(repo, query) if m["number"] != number]
    except Exception as e:
        print(f"  -> search error: {e}")
    if not related:
        print("FALLBACK: no related issues found")

    log("STEP 3", "Ask the LLM for a triage comment")
    related_text = (
        "\n".join(f"- #{m['number']} {m['title']} {m['url']}" for m in related)
        or "No related issues found."
    )
    user_prompt = prompts.TRIAGE_PROMPT.format(
        repo=repo,
        number=number,
        title=issue["title"],
        author=issue["author"],
        labels=", ".join(issue["labels"]) or "none",
        body=issue["body"][:2000] or "(empty)",
        related=related_text,
        allowed_labels=", ".join(LABELS),
    )
    comment = call_llm(prompts.SYSTEM_PROMPT, user_prompt)
    if not comment:
        print("FALLBACK: LLM unavailable, using template comment")
        comment = template_comment(issue, related, query)
    label = extract_label(comment)
    print("  -> draft comment:\n" + "\n".join("     | " + line for line in comment.splitlines()))
    print(f"  -> recommended label: {label}")

    log("STEP 4+5", "Post the comment and apply the label")
    add_comment(repo, number, comment, label=label)

    log("STEP 6", f"DONE in {time.time() - start:.1f}s")
    print(f"DONE {issue['url']}")


if __name__ == "__main__":
    main()
