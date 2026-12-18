# Issue Triage Agent

A minimal GitHub issue triage agent that runs from the terminal. Given a repo and an issue number, it reads the issue, searches the same repo for related issues with GitHub's own search API, has an LLM write a short triage comment (one-sentence summary, related issue links, one recommended label from `bug`, `enhancement`, `question`, `documentation`, `duplicate`, `needs-repro`, under 120 words), and posts that comment back to the issue, applying the recommended label. The terminal log is four short steps. Every tool call is a line starting with `TOOL CALL:`, so the run can be followed live and checked on the GitHub issue page.

## Setup

Requires Python 3.10+ and `requests` (`pip install requests`).

```bash
export GITHUB_TOKEN=...
# optional, pick one LLM provider:
export XAI_API_KEY=...
# or an OpenAI-compatible endpoint:
export OPENAI_API_KEY=...
export OPENAI_BASE_URL=https://api.openai.com/v1
export LLM_MODEL=gpt-4o-mini

python3 seed_demo.py <owner>/<repo>
```

Seeds two demo issues; safe to re-run (skips existing titles).

`GITHUB_TOKEN` needs read and write access to issues on the target repo. Write access is also needed to apply or create labels. If no model key is set, or the model call fails, the agent still posts a comment.

## Demo command

```bash
python3 agent.py <owner>/<repo> <issue_number>
```

## What the terminal shows

The log has four steps and exactly three `TOOL CALL:` lines:

1. `TOOL CALL: get_issue` reads the issue and prints the title, author, and labels.
2. `TOOL CALL: search_related_issues` prints the search keywords, then up to three matches. Each match is a title line and a URL on the next line.
3. The model writes the comment, which is printed under `Comment:`, followed by `Chosen label:`.
4. `TOOL CALL: add_comment` posts that comment and prints the comment URL and the applied label.

The run ends with:

```
DONE https://github.com/<owner>/<repo>/issues/<number>
Finished in <seconds>s
```

## Fallback behavior

If the search fails or finds nothing, the model is unavailable, or the label cannot be applied, the agent prints a line starting with `FALLBACK:` and keeps going. A comment is still posted, and the run still ends with `DONE`.
