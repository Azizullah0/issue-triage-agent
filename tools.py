"""The three GitHub tools the triage agent can call. Each prints a TOOL CALL line."""

import os

import requests

API = "https://api.github.com"
TIMEOUT = 15


def _headers() -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("ERROR: set the GITHUB_TOKEN environment variable.")
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def get_issue(repo: str, number: int) -> dict:
    """Fetch an issue via GET /repos/{repo}/issues/{number}.

    Returns a dict with title, body, labels, author and url.
    """
    print(f"TOOL CALL: get_issue({repo}, {number})")
    r = requests.get(f"{API}/repos/{repo}/issues/{number}", headers=_headers(), timeout=TIMEOUT)
    r.raise_for_status()
    data = r.json()
    issue = {
        "title": data["title"],
        "body": data.get("body") or "",
        "labels": [label["name"] for label in data.get("labels", [])],
        "author": data["user"]["login"],
        "url": data["html_url"],
    }
    labels = ", ".join(issue["labels"]) or "none"
    print(f"    Title:  {issue['title']}")
    print(f"    Author: @{issue['author']}")
    print(f"    Labels: {labels}")
    return issue


def search_related_issues(repo: str, query: str) -> list[dict]:
    """Search the same repo via GET /search/issues?q=repo:{repo}+{query}.

    Returns up to 3 matches, each with number, title and url.
    """
    keywords = ", ".join(query.split(" OR ")) if query else "none"
    print(f"TOOL CALL: search_related_issues({repo})")
    print(f"    Keywords: {keywords}")
    r = requests.get(
        f"{API}/search/issues",
        headers=_headers(),
        params={"q": f"repo:{repo} is:issue {query}", "per_page": 3},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    matches = [
        {"number": item["number"], "title": item["title"], "url": item["html_url"]}
        for item in r.json().get("items", [])[:3]
    ]
    if not matches:
        print("    Matches: none")
    for m in matches:
        print(f"    #{m['number']} {m['title']}")
        print(f"       {m['url']}")
    return matches


def add_comment(repo: str, number: int, body: str, label: str | None = None) -> dict:
    """Post a comment via POST /repos/{repo}/issues/{number}/comments.

    If label is given, also apply it via POST /repos/{repo}/issues/{number}/labels.
    Returns a dict with the comment url and the applied labels (or None).
    """
    print(f"TOOL CALL: add_comment({repo}, {number})")
    print(f"    Label: {label or 'none'}")
    r = requests.post(
        f"{API}/repos/{repo}/issues/{number}/comments",
        headers=_headers(),
        json={"body": body},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    result = {"comment_url": r.json()["html_url"], "labels": None}
    print(f"    Comment: {result['comment_url']}")

    if label:
        try:
            result["labels"] = _apply_label(repo, number, label)
            print(f"    Applied: {label}")
        except Exception as e:
            print(f"    Label error: {e}")
            print(f"FALLBACK: label not applied ({label})")
    return result


def _apply_label(repo: str, number: int, label: str) -> list[str]:
    """Apply a label; on 422 (unknown label) create it with color ededed and retry once."""
    url = f"{API}/repos/{repo}/issues/{number}/labels"
    lr = requests.post(url, headers=_headers(), json={"labels": [label]}, timeout=TIMEOUT)
    if lr.status_code == 422:
        print(f"    Label {label!r} is missing. Creating it, then retrying once.")
        cr = requests.post(
            f"{API}/repos/{repo}/labels",
            headers=_headers(),
            json={"name": label, "color": "ededed"},
            timeout=TIMEOUT,
        )
        cr.raise_for_status()
        lr = requests.post(url, headers=_headers(), json={"labels": [label]}, timeout=TIMEOUT)
    lr.raise_for_status()
    return [x["name"] for x in lr.json()]
