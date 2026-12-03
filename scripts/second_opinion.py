"""Post a second-opinion review of a pull request from an OpenRouter GPT-class model.

The script reads the tracked diff, the linked issue, asks OpenRouter once, and writes the
answer as a single PR comment. It is optional: without an OpenRouter key it does nothing.
"""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import subprocess
import sys
from typing import Any
from urllib import request

DEFAULT_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_GITHUB_API_URL = "https://api.github.com"
DEFAULT_MODEL = "openai/gpt-4o"
MARKER = "<!-- second-opinion -->"
SKIP_LINE = "second opinion skipped: no key"
BOT_LOGIN = "github-actions[bot]"
MAX_DIFF_CHARS = 200_000
PER_PAGE = 100
MAX_PAGES = 100

CLOSING_REFERENCE = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s*#(\d+)",
    re.IGNORECASE,
)


class NoRedirect(request.HTTPRedirectHandler):
    """Never follow a redirect, so the Authorization header is not sent to another host."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


OPENER = request.build_opener(NoRedirect)


def api_request(
    method: str, url: str, token: str, payload: dict[str, Any] | None = None
) -> Any:
    """Call a JSON HTTP API with a bearer token and return the decoded response."""
    headers = {
        "Accept": "application/json",
        "User-Agent": "learning-factory-second-opinion",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = request.Request(url, data=data, headers=headers, method=method)
    with OPENER.open(req, timeout=60) as response:
        body = response.read()
    if not body:
        return {}
    return json.loads(body.decode("utf-8"))


def tracked_diff(base: str) -> str:
    """Return `git diff <base>...HEAD` for tracked files, without `.env*` basenames."""
    names = subprocess.run(
        ["git", "--literal-pathspecs", "diff", "--name-only", "-z", f"{base}...HEAD"],
        check=True,
        capture_output=True,
    ).stdout
    chunks = []
    for raw in names.split(b"\0"):
        if not raw:
            continue
        path = os.fsdecode(raw)
        if posixpath.basename(path).startswith(".env"):
            continue
        diff = subprocess.run(
            ["git", "--literal-pathspecs", "diff", f"{base}...HEAD", "--", path],
            check=True,
            capture_output=True,
        ).stdout
        if diff:
            chunks.append(diff.decode("utf-8", "replace"))
    return "".join(chunks)


def closing_issue_number(body: str) -> int | None:
    """Return the first closing reference (`Closes #12`, `fixes #34`, ...) in a PR body."""
    match = CLOSING_REFERENCE.search(body or "")
    return int(match.group(1)) if match else None


def issue_text(issue: dict[str, Any] | None) -> str:
    if not issue:
        return "No linked issue reference was found in the pull request body."
    return f"Title: {issue.get('title') or ''}\n\n{issue.get('body') or ''}"


def build_messages(diff: str, issue: str) -> list[dict[str, str]]:
    note = ""
    if len(diff) > MAX_DIFF_CHARS:
        diff = diff[:MAX_DIFF_CHARS]
        note = f"(The diff was truncated to the first {MAX_DIFF_CHARS} characters.)\n"
    return [
        {
            "role": "user",
            "content": (
                "Act as a second reviewer from another company. Review this pull request "
                "diff against its linked issue. Flag correctness problems, missing tests, "
                "and security risks. Be concise.\n\n"
                f"Linked issue:\n{issue}\n\n"
                f"Diff:\n{note}{diff}\n"
            ),
        }
    ]


def is_own_comment(comment: dict[str, Any]) -> bool:
    """True for a marker comment written by the Actions bot (a comment with no `user`
    field at all, which GitHub never sends, is not rejected)."""
    if MARKER not in str(comment.get("body") or ""):
        return False
    if "user" not in comment:
        return True
    user = comment["user"]
    return (
        isinstance(user, dict)
        and user.get("login") == BOT_LOGIN
        and user.get("type") == "Bot"
    )


def marker_comment(comments: list[dict[str, Any]]) -> dict[str, Any] | None:
    for comment in comments:
        if isinstance(comment, dict) and is_own_comment(comment):
            return comment
    return None


def all_comments(github: str, repo: str, pr: int, token: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for page in range(1, MAX_PAGES + 1):
        batch = api_request(
            "GET",
            f"{github}/repos/{repo}/issues/{pr}/comments?per_page={PER_PAGE}&page={page}",
            token,
        )
        if not isinstance(batch, list):
            break
        found.extend(batch)
        if len(batch) < PER_PAGE:
            break
    return found


def run(args: argparse.Namespace, key: str) -> None:
    github = os.environ.get("GITHUB_API_URL", DEFAULT_GITHUB_API_URL).rstrip("/")
    openrouter = os.environ.get(
        "OPENROUTER_BASE_URL", DEFAULT_OPENROUTER_BASE_URL
    ).rstrip("/")
    token = os.environ.get("GITHUB_TOKEN", "")
    repo = args.repo
    pr = args.pr

    pull = api_request("GET", f"{github}/repos/{repo}/pulls/{pr}", token)
    issue_number = closing_issue_number(str(pull.get("body") or ""))
    issue = (
        api_request("GET", f"{github}/repos/{repo}/issues/{issue_number}", token)
        if issue_number is not None
        else None
    )

    payload = {
        "model": os.environ.get("OPENROUTER_MODEL") or DEFAULT_MODEL,
        "messages": build_messages(tracked_diff(args.base), issue_text(issue)),
    }
    answer = api_request("POST", f"{openrouter}/chat/completions", key, payload)
    try:
        content = answer["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("OpenRouter response has no message content") from exc

    comment_body = f"{MARKER}\n\n{str(content).strip()}\n"
    existing = marker_comment(all_comments(github, repo, pr, token))
    if existing:
        api_request(
            "PATCH",
            f"{github}/repos/{repo}/issues/comments/{existing['id']}",
            token,
            {"body": comment_body},
        )
    else:
        api_request(
            "POST",
            f"{github}/repos/{repo}/issues/{pr}/comments",
            token,
            {"body": comment_body},
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="GitHub repository as owner/name")
    parser.add_argument("--pr", required=True, type=int, help="pull request number")
    parser.add_argument("--base", required=True, help="base git ref for the diff")
    args = parser.parse_args(argv)

    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        print(SKIP_LINE)
        return 0

    try:
        run(args, key)
    except Exception as exc:  # noqa: BLE001 - the review is optional: never fail the check
        print(f"second opinion skipped: {type(exc).__name__}")
        return 0
    print("second opinion posted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
