# Issue Triage Agent

A minimal GitHub issue triage agent that runs from the terminal. Given a repo and an issue number, it reads the issue, searches the same repo for related issues with GitHub's own search API, has an LLM write a short triage comment (one-sentence summary, related issue links, one recommended label from `bug`, `enhancement`, `question`, `documentation`, `duplicate`, `needs-repro`, under 120 words), and posts that comment back to the issue, applying the recommended label. Every tool call is printed as a `TOOL CALL:` line so the whole run can be followed live in the terminal and checked on the GitHub issue page.

## Setup

Requires Python 3.10+ and `requests` (`pip install requests`).

```bash
export GITHUB_TOKEN=...
# optional, pick one LLM provider:
export XAI_API_KEY=...
# or
export OPENAI_API_KEY=...
```

`GITHUB_TOKEN` needs read/write access to issues on the target repo (write access is also needed to apply or create labels).

## Demo command

```bash
python agent.py <owner>/<repo> <issue_number>
```

## What the three `TOOL CALL:` lines mean

- `TOOL CALL: get_issue(...)` reads the issue's title, body, labels and author via `GET /repos/{owner}/{repo}/issues/{number}`.
- `TOOL CALL: search_related_issues(...)` searches the same repo for up to 3 related issues via `GET /search/issues`, using keywords from the title and the first 200 characters of the body.
- `TOOL CALL: add_comment(...)` posts the triage comment via `POST /repos/{owner}/{repo}/issues/{number}/comments` and applies the recommended label via `POST /repos/{owner}/{repo}/issues/{number}/labels`.

The run ends with a `DONE <issue url>` line.

## Fallback behavior

If the search fails or finds nothing, the LLM is unavailable, or the label can't be applied, the agent prints a `FALLBACK:` line and keeps going, so a comment is always posted and the run always ends with `DONE`.
