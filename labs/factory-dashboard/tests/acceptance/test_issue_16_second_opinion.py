"""Exam for issue #16: optional second-opinion PR review by an OpenRouter GPT-class model.

CONTRACT (the builder works from this)

.github/workflows/second-opinion.yml
  * has `pull_request` in its triggers;
  * one job checks out the repository with `fetch-depth: 0`, then runs
        python3 scripts/second_opinion.py --repo "$GITHUB_REPOSITORY" \
            --pr "${{ github.event.pull_request.number }}" \
            --base "${{ github.event.pull_request.base.sha }}"
    (the three values may come from env; the script path and the three flags are fixed);
  * its permissions (workflow-level or job-level) grant `contents: read` and either
    `pull-requests: write` or `issues: write`;
  * passes the key through env only, never inline in a `run:`:
        OPENROUTER_API_KEY: ${{ secrets.OPENROUTER_API_KEY }}
    and passes a GitHub token in env as GITHUB_TOKEN (`${{ secrets.GITHUB_TOKEN }}` or
    `${{ github.token }}`).

scripts/second_opinion.py   (repository root `scripts/`, Python 3 standard library only)

  CLI: python scripts/second_opinion.py --repo <owner/name> --pr <number> --base <git-ref>
  It runs inside the checked-out repository (cwd).

  Diff: `git diff <base>...HEAD` (three-dot, merge-base), tracked files only. Every path whose
  basename starts with `.env` is left out even when it is tracked. Untracked files never appear.

  Linked issue: read the PR body from GitHub and take the first closing reference
  (`close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved` + `#<n>`, case-insensitive);
  read that issue's title and body from GitHub.

  OpenRouter: one POST to `{OPENROUTER_BASE_URL}/chat/completions`, header
  `Authorization: Bearer $OPENROUTER_API_KEY`, and a JSON body with
      model: $OPENROUTER_MODEL (default `openai/gpt-4o`, a GPT-class model),
      messages: at least one user message whose content contains the diff and the issue text.
  Defaults: OPENROUTER_BASE_URL=https://openrouter.ai/api/v1,
            GITHUB_API_URL=https://api.github.com.

  Comment: posts the model's answer as one PR comment through the GitHub issue-comments API on
  the PR number. The body contains the marker `<!-- second-opinion -->`. On a rerun the script
  finds the existing comment with that marker and PATCHes it instead of POSTing a new one, so
  the PR ends with exactly one second-opinion comment.

  Skip: when OPENROUTER_API_KEY is unset or empty, the script makes zero HTTP requests
  (OpenRouter or GitHub), posts nothing, prints exactly the line
      second opinion skipped: no key
  on stdout and exits 0. The key is never printed, put in the payload or put in the comment.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import yaml

REPO = Path(__file__).resolve().parents[4]
SCRIPT = REPO / "scripts" / "second_opinion.py"
WORKFLOW = REPO / ".github" / "workflows" / "second-opinion.yml"

OWNER_REPO = "owner/repo"
PR = 7
ISSUE = 16
BASE = "main"
KEY = "sk-exam-fake-key-not-a-real-credential"
GH_TOKEN = "ghs-exam-fake-token-not-a-real-credential"
SKIP_LINE = "second opinion skipped: no key"
MARKER = "<!-- second-opinion -->"
ISSUE_TITLE = "Second-opinion contract issue"
ISSUE_BODY = "The linked issue body the model must read."
FINDINGS = "Second opinion: the change looks small and focused."


# ---- fake GitHub + OpenRouter ----------------------------------------------

class FakeAPI:
    def __init__(self) -> None:
        self.openrouter_requests: list[dict] = []
        self.requests: list[dict] = []
        self.comments: dict[tuple[str, int], list[dict]] = {}
        self.post_count = 0
        self.patch_count = 0
        self.pr_body = f"Closes #{ISSUE}"
        self.issue = {"title": ISSUE_TITLE, "body": ISSUE_BODY}
        self.findings = FINDINGS
        self._next_id = 1000
        handler = self._handler()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        api = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: object) -> None:
                pass

            def _record(self, body: bytes) -> None:
                api.requests.append(
                    {
                        "method": self.command,
                        "path": urlsplit(self.path).path,
                        "headers": {k.lower(): v for k, v in self.headers.items()},
                        "body": body,
                    }
                )

            def _body(self) -> bytes:
                length = int(self.headers.get("Content-Length") or 0)
                return self.rfile.read(length) if length else b""

            def _json(self, status: int, value: object) -> None:
                data = json.dumps(value).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self) -> None:
                path = urlsplit(self.path).path
                self._record(self._body())
                if not path.startswith("/github/repos/"):
                    self._json(404, {"error": "not found"})
                    return
                parts = path.removeprefix("/github/repos/").split("/")
                repo = f"{parts[0]}/{parts[1]}"
                if len(parts) == 4 and parts[2] == "pulls":
                    self._json(200, {"number": int(parts[3]), "body": api.pr_body})
                elif len(parts) == 4 and parts[2] == "issues":
                    self._json(200, api.issue)
                elif len(parts) == 5 and parts[2] == "issues" and parts[4] == "comments":
                    self._json(200, api.comments.get((repo, int(parts[3])), []))
                else:
                    self._json(404, {"error": "not found"})

            def do_POST(self) -> None:
                path = urlsplit(self.path).path
                raw = self._body()
                self._record(raw)
                if path == "/openrouter/chat/completions":
                    api.openrouter_requests.append(json.loads(raw.decode("utf-8")))
                    self._json(
                        200,
                        {"choices": [{"message": {"content": api.findings}}]},
                    )
                    return
                parts = path.removeprefix("/github/repos/").split("/")
                if (
                    path.startswith("/github/repos/")
                    and len(parts) == 5
                    and parts[2] == "issues"
                    and parts[4] == "comments"
                ):
                    repo = f"{parts[0]}/{parts[1]}"
                    key = (repo, int(parts[3]))
                    comment = {"id": api._next_id, "body": json.loads(raw)["body"]}
                    api._next_id += 1
                    api.comments.setdefault(key, []).append(comment)
                    api.post_count += 1
                    self._json(201, comment)
                else:
                    self._json(404, {"error": "not found"})

            def do_PATCH(self) -> None:
                path = urlsplit(self.path).path
                raw = self._body()
                self._record(raw)
                parts = path.removeprefix("/github/repos/").split("/")
                if (
                    path.startswith("/github/repos/")
                    and len(parts) == 5
                    and parts[2] == "issues"
                    and parts[3] == "comments"
                ):
                    wanted = int(parts[4])
                    for comments in api.comments.values():
                        for comment in comments:
                            if comment["id"] == wanted:
                                comment["body"] = json.loads(raw)["body"]
                                api.patch_count += 1
                                self._json(200, comment)
                                return
                self._json(404, {"error": "not found"})

        return Handler


@pytest.fixture
def api() -> FakeAPI:
    fake = FakeAPI()
    try:
        yield fake
    finally:
        fake.close()


# ---- git repository and script runner --------------------------------------

def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    )


def make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "exam@example.invalid")
    git(repo, "config", "user.name", "Exam")
    (repo / "app.py").write_text("print('hello')\n", encoding="utf-8")
    git(repo, "add", "app.py")
    git(repo, "commit", "-m", "base")

    git(repo, "checkout", "-b", "feature")
    (repo / "app.py").write_text("print('hello world')\n", encoding="utf-8")
    (repo / "feature.txt").write_text("TRACKED CHANGE\n", encoding="utf-8")
    (repo / "src").mkdir()
    (repo / "src" / "new.py").write_text("NEW_TRACKED_FILE = True\n", encoding="utf-8")
    (repo / ".env").write_text("TRACKED_ENV_SECRET=leak-me-tracked\n", encoding="utf-8")
    (repo / "config").mkdir()
    (repo / "config" / ".env.production").write_text(
        "NESTED_ENV_SECRET=leak-me-nested\n", encoding="utf-8"
    )
    git(repo, "add", "app.py", "feature.txt", "src/new.py", ".env", "config/.env.production")
    git(repo, "commit", "-m", "feature")

    (repo / "untracked.txt").write_text("UNTRACKED_SECRET=leak-me-untracked\n", encoding="utf-8")
    (repo / ".env.local").write_text(
        "UNTRACKED_ENV_SECRET=leak-me-untracked-env\n", encoding="utf-8"
    )
    return repo


def run_script(
    repo: Path,
    api: FakeAPI,
    *,
    key: str | None = KEY,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess:
    assert SCRIPT.is_file(), "scripts/second_opinion.py does not exist"
    env = os.environ.copy()
    for name in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "OPENROUTER_BASE_URL"):
        env.pop(name, None)
    env.update(
        {
            "OPENROUTER_BASE_URL": api.url + "/openrouter",
            "GITHUB_API_URL": api.url + "/github",
            "GITHUB_TOKEN": GH_TOKEN,
            "PYTHONUNBUFFERED": "1",
        }
    )
    if key is not None:
        env["OPENROUTER_API_KEY"] = key
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--repo",
            OWNER_REPO,
            "--pr",
            str(PR),
            "--base",
            BASE,
        ],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def comment_texts(api: FakeAPI) -> list[str]:
    return [c["body"] for c in api.comments.get((OWNER_REPO, PR), [])]


def outbound_text(api: FakeAPI) -> str:
    """Everything sent to OpenRouter, as one string to search for leaks."""
    return json.dumps(api.openrouter_requests)


# ---- the workflow (criterion 1 and the wiring) -----------------------------

def load_workflow() -> dict:
    assert WORKFLOW.is_file(), ".github/workflows/second-opinion.yml does not exist"
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def triggers(doc: dict) -> set[str]:
    on = doc.get("on", doc.get(True))
    if isinstance(on, str):
        return {on}
    return set(on or {})


def script_job(doc: dict) -> tuple[str, dict]:
    found = [
        (name, job)
        for name, job in (doc.get("jobs") or {}).items()
        for step in job.get("steps", [])
        if "scripts/second_opinion.py" in str(step.get("run", ""))
    ]
    assert len(found) == 1, "expected exactly one job that runs scripts/second_opinion.py"
    return found[0]


def job_env(job: dict) -> dict:
    env: dict = dict(job.get("env") or {})
    for step in job.get("steps", []):
        env.update(step.get("env") or {})
    return env


def permissions(doc: dict, job: dict) -> dict:
    merged = dict(doc.get("permissions") or {})
    merged.update(job.get("permissions") or {})
    return merged


def test_pull_request_workflow_runs_the_second_opinion_script():
    doc = load_workflow()
    assert "pull_request" in triggers(doc)
    name, job = script_job(doc)
    run = "\n".join(str(step.get("run", "")) for step in job.get("steps", []))
    assert "--repo" in run and "--pr" in run and "--base" in run, name


def test_workflow_checks_out_full_history_for_the_diff():
    _, job = script_job(load_workflow())
    checkouts = [
        step for step in job.get("steps", [])
        if str(step.get("uses", "")).startswith("actions/checkout")
    ]
    assert checkouts, "the script job has no actions/checkout step"
    assert any(str((step.get("with") or {}).get("fetch-depth")) == "0" for step in checkouts)


def test_workflow_grants_the_permissions_the_script_needs():
    doc = load_workflow()
    _, job = script_job(doc)
    perms = permissions(doc, job)
    assert perms.get("contents") == "read"
    assert perms.get("pull-requests") == "write" or perms.get("issues") == "write"


def test_workflow_passes_the_key_and_the_github_token_through_env_only():
    doc = load_workflow()
    _, job = script_job(doc)
    env = job_env(job)
    assert str(env.get("OPENROUTER_API_KEY", "")).strip() == (
        "${{ secrets.OPENROUTER_API_KEY }}"
    )
    assert str(env.get("GITHUB_TOKEN", "")).strip() in {
        "${{ secrets.GITHUB_TOKEN }}",
        "${{ github.token }}",
    }
    for step in job.get("steps", []):
        assert "secrets.OPENROUTER_API_KEY" not in str(step.get("run", ""))


# ---- criterion 2: missing key ---------------------------------------------

@pytest.mark.parametrize("missing", [None, ""], ids=["unset", "empty"])
def test_missing_key_logs_the_exact_skip_line_and_posts_nothing(tmp_path, api, missing):
    repo = make_repo(tmp_path)
    proc = run_script(repo, api, key=missing)
    assert proc.returncode == 0, proc.stderr
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    assert lines == [SKIP_LINE]
    assert api.openrouter_requests == []
    assert api.post_count == 0
    assert api.comments == {}


def test_missing_key_makes_no_http_request_at_all(tmp_path, api):
    repo = make_repo(tmp_path)
    proc = run_script(repo, api, key=None)
    assert proc.returncode == 0, proc.stderr
    assert api.requests == []


# ---- criterion 1 and (d): what goes to OpenRouter --------------------------

def test_payload_sent_to_openrouter_contains_the_diff_and_the_linked_issue(tmp_path, api):
    repo = make_repo(tmp_path)
    proc = run_script(repo, api)
    assert proc.returncode == 0, proc.stderr
    assert len(api.openrouter_requests) == 1
    sent = json.dumps(api.openrouter_requests[0])
    assert "TRACKED CHANGE" in sent
    assert "NEW_TRACKED_FILE" in sent
    assert ISSUE_TITLE in sent
    assert ISSUE_BODY in sent


def test_payload_uses_a_gpt_class_model_and_the_authorization_header(tmp_path, api):
    repo = make_repo(tmp_path)
    proc = run_script(repo, api)
    assert proc.returncode == 0, proc.stderr
    paths = [r["path"] for r in api.requests]
    assert "/openrouter/chat/completions" in paths
    request = next(r for r in api.requests if r["path"] == "/openrouter/chat/completions")
    assert request["headers"]["authorization"] == f"Bearer {KEY}"
    assert str(api.openrouter_requests[0]["model"]).startswith("openai/gpt")


# ---- criterion 3 and (c): only tracked, non-env diff ----------------------

def test_only_tracked_file_diff_is_sent_untracked_and_env_files_are_excluded(tmp_path, api):
    repo = make_repo(tmp_path)
    proc = run_script(repo, api)
    assert proc.returncode == 0, proc.stderr
    sent = outbound_text(api)
    assert "TRACKED CHANGE" in sent
    assert "leak-me-untracked" not in sent
    assert "leak-me-untracked-env" not in sent
    assert "leak-me-tracked" not in sent
    assert "leak-me-nested" not in sent


def test_secret_values_and_the_key_never_appear_in_the_payload_or_comment(tmp_path, api):
    repo = make_repo(tmp_path)
    proc = run_script(repo, api)
    assert proc.returncode == 0, proc.stderr
    sent = outbound_text(api) + "\n" + "\n".join(comment_texts(api)) + proc.stdout + proc.stderr
    assert KEY not in sent
    assert GH_TOKEN not in sent
    assert "leak-me-tracked" not in sent
    assert "leak-me-nested" not in sent


# ---- criterion 1 and (e): one PR comment, updated on rerun ----------------

def test_first_run_posts_one_pr_comment_with_the_findings(tmp_path, api):
    repo = make_repo(tmp_path)
    proc = run_script(repo, api)
    assert proc.returncode == 0, proc.stderr
    bodies = comment_texts(api)
    assert len(bodies) == 1
    assert api.post_count == 1
    assert MARKER in bodies[0]
    assert FINDINGS in bodies[0]


def test_rerunning_updates_the_comment_and_never_creates_a_second_one(tmp_path, api):
    repo = make_repo(tmp_path)
    first = run_script(repo, api)
    assert first.returncode == 0, first.stderr
    second = run_script(repo, api, extra_env={"OPENROUTER_MODEL": "openai/gpt-4o"})
    assert second.returncode == 0, second.stderr
    bodies = comment_texts(api)
    assert len(bodies) == 1
    assert api.post_count == 1
    assert api.patch_count >= 1
    assert MARKER in bodies[0]
    assert FINDINGS in bodies[0]
