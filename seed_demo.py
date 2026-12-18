"""Create the two demo issues if those titles are not already in the repo."""

import os
import sys

import requests

API = "https://api.github.com"
SEEDS = [
    (
        "Crash when uploading a file larger than 10MB",
        "When I upload a file larger than 10MB, the app crashes immediately.\n"
        "\n"
        "Steps to reproduce:\n"
        "1. Open the upload dialog\n"
        "2. Select a file of about 12MB\n"
        "3. Click upload\n"
        "\n"
        "Expected: the file uploads.\n"
        "Actual: the app crashes and the error log shows an unhandled exception.\n"
        "\n"
        "The file size seems to be the trigger. Smaller files work fine.\n",
    ),
    (
        "Upload fails for large files",
        "Uploading large files fails with a crash in the upload handler.\n"
        "\n"
        "This looks related to the file size limit. Uploading small files works, "
        "but large files trigger an error in the error log.\n"
        "\n"
        "Possibly the same crash as the 10MB upload issue.\n",
    ),
]


def fail(message: str) -> None:
    print(message)
    raise SystemExit(1)


def call(method: str, url: str, headers: dict, payload: dict | None = None) -> dict | list:
    response = requests.request(method, url, headers=headers, json=payload, timeout=30)
    if not 200 <= response.status_code < 300:
        message = ""
        try:
            message = response.json().get("message") or ""
        except ValueError:
            message = ""
        if message:
            fail(f"HTTP {response.status_code}: {message}")
        fail(f"HTTP {response.status_code}")
    return response.json()


def main() -> None:
    if len(sys.argv) != 2 or "/" not in sys.argv[1]:
        fail("Usage: python3 seed_demo.py <owner/repo>")
    repo = sys.argv[1]
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        fail("ERROR: set the GITHUB_TOKEN environment variable.")

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
    }
    existing = call(
        "GET",
        f"{API}/repos/{repo}/issues?state=all&per_page=100",
        headers,
    )
    by_title = {}
    if isinstance(existing, list):
        for issue in existing:
            by_title.setdefault(issue.get("title"), issue.get("number"))

    numbers = []
    for title, body in SEEDS:
        number = by_title.get(title)
        if number is not None:
            print(f"skip (exists): {title} (#{number})")
            numbers.append(number)
            continue
        created = call(
            "POST",
            f"{API}/repos/{repo}/issues",
            headers,
            {"title": title, "body": body},
        )
        number = created["number"]
        print(f"created #{number}: {title}")
        numbers.append(number)

    print(f"SEEDED {repo} #{numbers[0]} #{numbers[1]}")


if __name__ == "__main__":
    main()
