"""Unit tests for scripts/second_opinion.py (#16, review round 1 fixes)."""
from __future__ import annotations

import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import second_opinion as m

MARKER = m.MARKER
BOT = {"login": "github-actions[bot]", "type": "Bot"}


class Fake:
    def __init__(self) -> None:
        self.comments: list[dict] = []
        self.sent: list[dict] = []
        self.openrouter_status = 200
        self.openrouter_json: object = {"choices": [{"message": {"content": "findings"}}]}
        self.redirect_to: str | None = None
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: object) -> None:
                pass

            def _reply(self, status: int, value: object, headers: dict | None = None) -> None:
                data = json.dumps(value).encode()
                self.send_response(status)
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _go(self) -> None:
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                url = urlsplit(self.path)
                outer.sent.append({"m": self.command, "p": url.path, "b": raw})
                if url.path.endswith("/chat/completions"):
                    if outer.redirect_to:
                        self._reply(302, {}, {"Location": outer.redirect_to})
                    else:
                        self._reply(outer.openrouter_status, outer.openrouter_json)
                elif "/pulls/" in url.path:
                    self._reply(200, {"body": ""})
                elif self.command == "GET":
                    q = parse_qs(url.query)
                    size = int(q["per_page"][0])
                    page = int(q["page"][0])
                    self._reply(200, outer.comments[(page - 1) * size : page * size])
                elif self.command == "POST":
                    self._reply(201, {"id": 9999})
                else:
                    self._reply(200, {})

            do_GET = do_POST = do_PATCH = _go

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def methods(self) -> list[str]:
        return [r["m"] for r in self.sent]


@pytest.fixture
def fake():
    f = Fake()
    yield f
    f.server.shutdown()
    f.server.server_close()


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    git(tmp_path, "init", "-b", "main")
    git(tmp_path, "config", "user.email", "t@example.invalid")
    git(tmp_path, "config", "user.name", "t")
    (tmp_path / ".env").write_text("SECRET=base-env\n")
    (tmp_path / "a.txt").write_text("one\n")
    git(tmp_path, "add", ".env", "a.txt")
    git(tmp_path, "commit", "-m", "base")
    git(tmp_path, "checkout", "-b", "feature")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def commit_all(repo: Path) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "change")


def run_main(monkeypatch, fake: Fake, capsys, key: str | None = "test-key"):
    monkeypatch.setenv("GITHUB_API_URL", fake.url + "/gh")
    monkeypatch.setenv("OPENROUTER_BASE_URL", fake.url + "/or")
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    if key is None:
        monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    else:
        monkeypatch.setenv("OPENROUTER_API_KEY", key)
    code = m.main(["--repo", "o/r", "--pr", "7", "--base", "main"])
    return code, capsys.readouterr().out


# ---- 1: literal pathspecs ----------------------------------------------------

def test_glob_looking_filename_does_not_pull_in_env_hunk(repo):
    (repo / ".env").write_text("SECRET=changed-env\n")
    (repo / "[.]env").write_text("GLOB_NAME_CONTENT\n")
    commit_all(repo)
    diff = m.tracked_diff("main")
    assert "GLOB_NAME_CONTENT" in diff
    assert "changed-env" not in diff
    assert "base-env" not in diff


def test_star_named_file_does_not_expand(repo):
    try:
        (repo / "*").write_text("STAR_CONTENT\n")
    except OSError:
        pytest.skip("filesystem does not allow a file named *")
    (repo / ".env").write_text("SECRET=changed-env\n")
    commit_all(repo)
    diff = m.tracked_diff("main")
    assert "STAR_CONTENT" in diff
    assert "changed-env" not in diff


def test_env_basenames_excluded_at_any_depth(repo):
    (repo / "deep" / "er").mkdir(parents=True)
    (repo / "deep" / "er" / ".env.prod").write_text("NESTED_SECRET\n")
    (repo / "deep" / "ok.txt").write_text("VISIBLE\n")
    commit_all(repo)
    diff = m.tracked_diff("main")
    assert "VISIBLE" in diff
    assert "NESTED_SECRET" not in diff


def test_file_becoming_a_folder_does_not_send_its_env(repo):
    (repo / "cfg").write_text("PLAIN_FILE\n")
    commit_all(repo)
    git(repo, "branch", "-f", "main", "HEAD")
    git(repo, "rm", "-q", "cfg")
    (repo / "cfg").mkdir()
    (repo / "cfg" / ".env").write_text("ENVSECRET=1\n")
    (repo / "cfg" / "ok.txt").write_text("VISIBLE\n")
    commit_all(repo)
    diff = m.tracked_diff("main")
    assert "VISIBLE" in diff
    assert "ENVSECRET" not in diff


def test_folder_becoming_a_file_does_not_send_its_env(repo):
    (repo / "cfg").mkdir()
    (repo / "cfg" / ".env").write_text("ENVSECRET=1\n")
    commit_all(repo)
    git(repo, "branch", "-f", "main", "HEAD")
    git(repo, "rm", "-q", "-r", "cfg")
    (repo / "cfg").write_text("PLAIN_FILE\n")
    commit_all(repo)
    diff = m.tracked_diff("main")
    assert "PLAIN_FILE" in diff
    assert "ENVSECRET" not in diff


def test_files_inside_an_env_folder_are_not_sent(repo):
    (repo / ".envs").mkdir()
    (repo / ".envs" / "prod.txt").write_text("FOLDER_SECRET\n")
    (repo / "b.txt").write_text("VISIBLE\n")
    commit_all(repo)
    diff = m.tracked_diff("main")
    assert "VISIBLE" in diff
    assert "FOLDER_SECRET" not in diff


# ---- 2: never fail the check ---------------------------------------------------

def test_no_key_prints_exact_line_and_makes_no_call(fake, repo, monkeypatch, capsys):
    code, out = run_main(monkeypatch, fake, capsys, key=None)
    assert (code, out) == (0, "second opinion skipped: no key\n")
    assert fake.sent == []


@pytest.mark.parametrize("status", [402, 429, 500, 503])
def test_openrouter_http_error_is_skipped_with_class_name_only(
    fake, repo, monkeypatch, capsys, status
):
    fake.openrouter_status = status
    fake.openrouter_json = {"error": "SECRET-BODY test-key"}
    code, out = run_main(monkeypatch, fake, capsys)
    assert (code, out) == (0, "second opinion skipped: HTTPError\n")
    assert fake.methods() == ["GET", "POST"]


def test_missing_choices_is_skipped(fake, repo, monkeypatch, capsys):
    fake.openrouter_json = {"error": "nope"}
    code, out = run_main(monkeypatch, fake, capsys)
    assert (code, out) == (0, "second opinion skipped: RuntimeError\n")


def test_unreachable_server_is_skipped(fake, repo, monkeypatch, capsys):
    fake.server.shutdown()
    fake.server.server_close()
    code, out = run_main(monkeypatch, fake, capsys)
    assert code == 0
    assert out == "second opinion skipped: URLError\n"


def test_redirect_is_not_followed(fake, repo, monkeypatch, capsys):
    other = Fake()
    try:
        fake.redirect_to = other.url + "/steal"
        code, out = run_main(monkeypatch, fake, capsys)
        assert (code, out) == (0, "second opinion skipped: HTTPError\n")
        assert other.sent == []
    finally:
        other.server.shutdown()
        other.server.server_close()


def test_long_diff_is_cut_and_flagged():
    messages = m.build_messages("x" * (m.MAX_DIFF_CHARS + 50), "issue")
    content = messages[0]["content"]
    assert "truncated" in content
    assert content.count("x") == m.MAX_DIFF_CHARS
    assert "truncated" not in m.build_messages("short", "issue")[0]["content"]


# ---- 3: only the bot's own comment is updated -----------------------------------

def test_foreign_marker_comment_is_not_patched(fake, repo, monkeypatch, capsys):
    fake.comments = [
        {"id": 1, "body": MARKER, "user": {"login": "mallory", "type": "User"}},
        {"id": 2, "body": MARKER, "user": {"login": "github-actions[bot]", "type": "User"}},
    ]
    code, out = run_main(monkeypatch, fake, capsys)
    assert (code, out) == (0, "second opinion posted\n")
    assert "PATCH" not in fake.methods()
    assert fake.methods()[-1] == "POST"


def test_bot_marker_comment_is_patched(fake, repo, monkeypatch, capsys):
    fake.comments = [{"id": 5, "body": MARKER, "user": BOT}]
    run_main(monkeypatch, fake, capsys)
    assert fake.sent[-1]["m"] == "PATCH"
    assert fake.sent[-1]["p"].endswith("/comments/5")


def test_comments_are_read_across_every_page(fake, repo, monkeypatch, capsys):
    fake.comments = [{"id": i, "body": "hi", "user": {"login": "x", "type": "User"}} for i in range(100)]
    fake.comments.append({"id": 777, "body": MARKER, "user": BOT})
    run_main(monkeypatch, fake, capsys)
    assert fake.sent[-1]["m"] == "PATCH"
    assert fake.sent[-1]["p"].endswith("/comments/777")
