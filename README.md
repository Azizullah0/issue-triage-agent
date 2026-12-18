# Issue Triage Agent

A terminal agent that triages one GitHub issue. It reads the issue, finds related issues in the same repository, posts a short comment, and applies one label.

**Live demo:** [Azizullah0/issue-triage-agent#1](https://github.com/Azizullah0/issue-triage-agent/issues/1). The comment and the `bug` label on that issue were posted by this agent.

## What it does

```bash
python3 agent.py <owner>/<repo> <issue_number>
```

1. **Read the issue.** Title, body, author, and current labels.
2. **Search the same repository.** Up to three related issues, using GitHub search.
3. **Write the comment.** A language model returns a comment under 120 words: one-sentence summary, links to the related issues it was given, and one label from `bug`, `enhancement`, `question`, `documentation`, `duplicate`, or `needs-repro`.
4. **Post it.** The comment is added to the issue and the label is applied.

Every tool call is printed as `TOOL CALL:`, so the run can be followed in the terminal and checked on the issue page. The run ends with the issue URL:

```
DONE https://github.com/<owner>/<repo>/issues/<number>
Finished in <seconds>s
```

If no model key is set, or the model call fails, the agent still posts a shorter comment built from the issue and the search results, then finishes.

## Requirements

- Python 3.10 or newer
- A GitHub token that can read and write issues on the target repository, including creating labels

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
```

Set `GITHUB_TOKEN` in `.env`. To let a model write the comment, set one provider:

```bash
# xAI Grok
XAI_API_KEY=...
LLM_MODEL=grok-4.3

# or any OpenAI-compatible endpoint
OPENAI_API_KEY=...
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

Variables already set in the shell are left as they are. `.env` is not committed.

Create two sample issues. Titles that already exist are skipped:

```bash
python3 seed_demo.py <owner>/<repo>
```

## Example

```bash
python3 agent.py Azizullah0/issue-triage-agent 1
```

## Project layout

| File | Purpose |
| --- | --- |
| `agent.py` | Runs the four steps, calls the model, and reads the recommended label |
| `tools.py` | GitHub tools: read an issue, search related issues, post the comment and label |
| `prompts.py` | Instructions for the comment: summary, related links, one allowed label, under 120 words |
| `seed_demo.py` | Creates the two sample issues used in the demo |

## Fallback

If search fails, the model is unavailable, or the label cannot be applied, the agent prints a line starting with `FALLBACK:` and keeps going. A comment is still posted, and the run still ends with `DONE`.

## License

[MIT](LICENSE)
