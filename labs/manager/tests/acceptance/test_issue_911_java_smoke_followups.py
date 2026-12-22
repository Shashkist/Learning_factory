"""Acceptance tests for issue #911: follow-ups of the java smoke lab (review of #907, #839).

1. server-smoke.yml: the job's `timeout-minutes` holds the worst case of every client bound (read
   from the client step: limit plus kill-after of each `timeout`) with 10 minutes to spare.
2. java-smoke check.sh: item 2 passes only on the checker output `C ok` then `X 1 0 4`.
3. java_smoke.py and tasks.py share one `run` / `_run` / `main` implementation, and no file
   imports a private name of tasks.py.
4. theory.en.md and theory.he.md explain "method" where the word is first used.

check.sh runs for real under `sh`, with `su` and `lf-javacheck` stubbed on PATH. The stubbed
checker outputs are the shapes JavaCheck.java prints: one line per case, `X <case> <rc> <output>`,
with the line breaks of the program's output written as `|`. All names and ids are synthetic.

The clients' good runs and step-level failures stay covered by the #128 and #839 exams.
"""

import ast
import os
import re
import shutil
import subprocess
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "server-smoke.yml"
SMOKE_DIR = REPO_ROOT / "labs" / "deploy" / "smoke"
LAB_DIR = REPO_ROOT / "labs" / "content" / "smoke" / "java-smoke"
CHECK_SH = LAB_DIR / "tasks" / "01-print-four" / "check.sh"


def text(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(REPO_ROOT)} is missing"
    return path.read_text(encoding="utf-8")


# ================================================================ criterion 1: the job bound

MARGIN_S = 600  # checkout, python and pip, ssh retries, the gone-checks, cleanup and disable
TIMEOUT_CALL = re.compile(r"\btimeout\s+-k\s+(\d+)\s+(\d+)\s+python\s+(\S+)")
CLIENTS = {"terminal.py", "tasks.py", "java_smoke.py", "soak.py"}


def _job() -> dict:
    return yaml.safe_load(text(WORKFLOW))["jobs"]["smoke"]


def _client_bounds() -> dict[str, int]:
    step = next(s for s in _job()["steps"] if s.get("id") == "client")
    return {
        Path(script).name: int(kill) + int(limit)
        for kill, limit, script in TIMEOUT_CALL.findall(step["run"])
    }


def test_c1_the_job_timeout_covers_every_client_bound_with_ten_minutes_to_spare():
    """`timeout-minutes` >= sum of (limit + kill-after) of the four clients + 600 s.

    Today's bounds are 310 + 310 + 310 + 1510 = 2440 s, so the job needs at least 3040 s (51 min).
    Without the spare time the job limit cancels the run and the cleanup step never runs.
    """
    bounds = _client_bounds()
    assert set(bounds) == CLIENTS, f"every client must run under `timeout -k`: {bounds}"
    minutes = _job().get("timeout-minutes")
    assert minutes is not None, "the smoke job has no timeout-minutes"
    need = sum(bounds.values()) + MARGIN_S
    assert int(minutes) * 60 >= need, (
        f"timeout-minutes {minutes} ({int(minutes) * 60} s) does not cover the clients' "
        f"{sum(bounds.values())} s plus {MARGIN_S} s of headroom ({need} s)"
    )


def test_c1_the_leftover_check_still_runs_after_a_failed_smoke():
    """The cleanup step keeps `!cancelled()` (no `success()` default) in its condition."""
    step = next(
        s for s in _job()["steps"]
        if s.get("name") == "Check the lab firewall rule and leftover lab containers"
    )
    assert "!cancelled()" in str(step.get("if", "")).replace(" ", ""), step.get("if")


def _job_comment_blocks() -> list[str]:
    body = text(WORKFLOW)
    body = body[body.index("\n  smoke:") :]
    blocks: list[list[str]] = [[]]
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            blocks[-1].append(stripped.lstrip("# "))
        elif blocks[-1]:
            blocks.append([])
    return [" ".join(b).lower() for b in blocks if b]


def test_c1_the_comment_at_the_clients_names_the_three_clients_and_the_job_bound():
    """One comment in the smoke job names the terminal, task and java clients and the job limit
    that their bounds stay under; no comment there still speaks of "both clients".
    """
    blocks = _job_comment_blocks()
    stale = [b for b in blocks if "both clients" in b]
    assert not stale, f"the comment still counts two clients: {stale}"
    wanted = (r"\bterminal\b", r"\btasks?\b", r"\bjava\b", r"job (limit|timeout)|timeout-minutes")
    assert any(all(re.search(w, b) for w in wanted) for b in blocks), (
        f"no comment names the terminal, task and java clients and the job limit: {blocks}"
    )


# ================================================================ criterion 2: exact check output


def _find_sh() -> str | None:
    if sys.platform == "win32":
        for c in (r"C:\Program Files\Git\bin\sh.exe", r"C:\Program Files\Git\usr\bin\sh.exe"):
            if Path(c).is_file():
                return c
        return None
    return shutil.which("sh")


SH = _find_sh()
needs_sh = pytest.mark.skipif(SH is None, reason="needs a POSIX sh")

# `su student ... -c CMD`: run CMD as the current user, with /home/student moved into tmp
SU_STUB = """#!/bin/sh
while [ $# -gt 0 ] && [ "$1" != -c ]; do shift; done
cmd=$(printf '%s' "$2" | sed "s#/home/student#$FAKE_HOME#g")
exec sh -c "$cmd"
"""
JAVACHECK_STUB = """#!/bin/sh
echo "$*" >> "$STUB_DIR/javacheck.log"
cat "$STUB_DIR/javacheck.out"
"""


def _run_check(tmp_path: Path, checker_output: str) -> subprocess.CompletedProcess:
    assert SH
    stubs, home = tmp_path / "stubs", tmp_path / "home"
    stubs.mkdir()
    (home / "hello").mkdir(parents=True)
    (home / "hello" / "Main.java").write_text("class Main {}\n", encoding="utf-8")
    for name, body in (("su", SU_STUB), ("lf-javacheck", JAVACHECK_STUB)):
        (stubs / name).write_bytes(body.encode())
        (stubs / name).chmod(0o755)
    (stubs / "javacheck.out").write_bytes(checker_output.encode())
    script = tmp_path / "check.sh"
    script.write_bytes(CHECK_SH.read_bytes())
    env = dict(os.environ, STUB_DIR=stubs.as_posix(), FAKE_HOME=home.as_posix())
    # Git's sh puts its own directories first: put the stubs in front from inside the shell
    res = subprocess.run(
        [
            SH, "-c",
            'PATH="$(cygpath -u "$STUB_DIR" 2>/dev/null || echo "$STUB_DIR"):$PATH"; '
            'export PATH; exec sh "$0"',
            script.as_posix(),
        ],
        env=env, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL,
    )
    assert (stubs / "javacheck.log").is_file(), f"lf-javacheck never ran: {res.stdout}{res.stderr}"
    return res


def _lines(res: subprocess.CompletedProcess) -> list[str]:
    return [ln for ln in res.stdout.splitlines() if ln.strip()]


@needs_sh
def test_c2_item_2_passes_on_exactly_c_ok_then_x_1_0_4(tmp_path):
    """What the checker prints for a Main that prints 4 and returns."""
    res = _run_check(tmp_path, "C ok\nX 1 0 4\n")
    assert res.returncode == 0, res.stdout + res.stderr
    assert _lines(res) == ["PASS 1", "PASS 2"]


@needs_sh
@pytest.mark.parametrize(
    "output",
    [
        # real checker shapes
        pytest.param("C ok\nX 1 0 5|X 1 0 4\n", id="prints-5-then-X-1-0-4"),
        pytest.param("C ok\nX 1 0 X 1 0 4\n", id="prints-X-1-0-4"),
        pytest.param("C ok\nX 1 0 4 X 1 0 4\n", id="prints-4-X-1-0-4"),
        pytest.param("C ok\nX 1 0 4|\n", id="prints-4-and-a-blank-line"),
        pytest.param("C ok\nX 1 0 40\n", id="prints-40"),
        pytest.param("C ok\nX 1 1 4\n", id="prints-4-then-exits"),
        pytest.param("C ok\nX 1 0\n", id="prints-nothing"),
        # anything but the two expected lines
        pytest.param("5\nX 1 0 4\n", id="no-C-ok-line"),
        pytest.param("C ok\n5\nX 1 0 4\n", id="extra-line-between"),
        pytest.param("C ok\nX 1 0 5\nX 1 0 4\n", id="extra-case-line"),
        pytest.param("", id="no-output"),
    ],
)
def test_c2_item_2_fails_on_any_other_checker_output(tmp_path, output):
    """No suffix match: every other output is "should print 4 and nothing else"."""
    res = _run_check(tmp_path, output)
    assert res.returncode != 0, f"check.sh passed on {output!r}: {res.stdout}"
    lines = _lines(res)
    assert lines[0] == "PASS 1" and len(lines) == 2, res.stdout
    assert lines[1].startswith("FAIL 2 "), res.stdout
    assert "should print 4 and nothing else" in lines[1], res.stdout


@needs_sh
def test_c2_a_compile_error_is_still_reported_as_one(tmp_path):
    """The exact match must not swallow the `C fail` answer."""
    res = _run_check(tmp_path, "C fail 1 a `;` is missing\n")
    assert res.returncode != 0
    assert "does not compile" in res.stdout and "a `;` is missing" in res.stdout, res.stdout


# ================================================================ criterion 3: one shared client

CLIENT_FILES = ("tasks.py", "java_smoke.py")
LABS = {"tasks.py": "smoke-tasks", "java_smoke.py": "java-smoke"}
OWN_FLOW = {"terminal", "soak"}  # their own smoke flows, not part of this criterion
SMOKE_ID = "990000000000000000000000000001"
PASSWORD = "smoke-911-" + "pw-0001"  # throwaway


def _tree(path: Path) -> ast.Module:
    return ast.parse(text(path))


def _imports(tree: ast.Module) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
        elif isinstance(node, ast.Import):
            found.update(a.name.split(".")[0] for a in node.names)
    return found


def _client_modules() -> dict[str, ast.Module]:
    """The two clients and every smoke module they import, without the other smoke flows."""
    local = {p.stem for p in SMOKE_DIR.glob("*.py")}
    todo = [Path(n).stem for n in CLIENT_FILES]
    seen: dict[str, ast.Module] = {}
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen[name] = _tree(SMOKE_DIR / f"{name}.py")
        todo.extend((_imports(seen[name]) & local) - OWN_FLOW)
    return seen


def _call_sites(name: str) -> list[str]:
    sites = []
    for module, tree in _client_modules().items():
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            if (isinstance(f, ast.Name) and f.id == name) or (
                isinstance(f, ast.Attribute)
                and f.attr == name
                and isinstance(f.value, ast.Name)
                and f.value.id == "lab_api"
            ):
                sites.append(f"{module}.py:{node.lineno}")
    return sites


def _literal_sites(fragment: str) -> list[str]:
    """Where a message is written in code (docstrings do not count)."""
    sites = []
    for module, tree in _client_modules().items():
        docstrings = {
            id(n.body[0].value)
            for n in ast.walk(tree)
            if isinstance(n, ast.Module | ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
            and n.body and isinstance(n.body[0], ast.Expr)
        }
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant) and isinstance(node.value, str)
                and id(node) not in docstrings and fragment in node.value
            ):
                sites.append(f"{module}.py:{node.lineno}")
    return sites


@pytest.mark.parametrize("name", ["login", "start", "run_then_end"])
def test_c3_login_start_and_end_handling_are_written_once_for_both_clients(name):
    """`run` / `_run`: one call site, so a fix to login, start or end is made once."""
    sites = _call_sites(name)
    assert len(sites) == 1, f"`{name}(...)` must be called in one place only, found {sites}"


@pytest.mark.parametrize(
    "message", ["ok start ", "smoke failed: ", "SMOKE_TIMEOUT must be a number"]
)
def test_c3_main_and_failure_reporting_are_written_once_for_both_clients(message):
    """`main`: the argument, environment and failure reporting code exists once."""
    sites = _literal_sites(message)
    assert len(sites) == 1, f"{message!r} must be written in one place only, found {sites}"


def test_c3_no_file_imports_or_reaches_for_a_private_name_of_tasks_py():
    """No `from tasks import _x` and no `tasks._x` in another file of labs/deploy/smoke."""
    bad = []
    for path in sorted(SMOKE_DIR.glob("*.py")):
        if path.name == "tasks.py":
            continue
        tree = _tree(path)
        aliases = {
            a.asname or a.name
            for n in ast.walk(tree) if isinstance(n, ast.Import)
            for a in n.names if a.name == "tasks"
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "tasks":
                bad += [
                    f"{path.name}: {a.name}"
                    for a in node.names if a.name.startswith("_") or a.name == "*"
                ]
            elif (
                isinstance(node, ast.Attribute) and node.attr.startswith("_")
                and isinstance(node.value, ast.Name) and node.value.id in aliases
            ):
                bad.append(f"{path.name}: tasks.{node.attr}")
    assert not bad, f"private names of tasks.py used in other files: {bad}"


class _Manager(BaseHTTPRequestHandler):
    """Login, start and end of a fake manager; no terminal (the upgrade is refused)."""

    def log_message(self, *args):
        pass

    def _send(self, code: int, body: bytes = b"", cookie: str | None = None):
        self.send_response(code)
        if cookie:
            self.send_header("Set-Cookie", f"lf_session={cookie}; Path=/; HttpOnly")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(404)

    def do_POST(self):
        srv = self.server
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        srv.calls.append((self.path, raw.decode()))
        if self.path == "/api/auth/login":
            if srv.mode == "login_refused":
                self._send(401)
            else:
                self._send(200, b"{}", cookie="fake-cookie-911")
        elif self.path == "/api/sessions":
            if srv.mode == "start_refused":
                self._send(500)
            else:
                self._send(201, f'{{"id": "{srv.sid}"}}'.encode())
        elif self.path == f"/api/sessions/{srv.sid}/end":
            self._send(204)
        else:
            self._send(404)


@pytest.fixture
def manager():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Manager)
    srv.calls, srv.mode, srv.sid = [], "good", str(uuid.uuid4())
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def _client(script: str, *args: str, **env_over: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("SMOKE_", "LF_"))}
    env.update(SMOKE_ID=SMOKE_ID, SMOKE_PASSWORD=PASSWORD, SMOKE_TIMEOUT="8")
    env.update(env_over)
    res = subprocess.run(
        [sys.executable, str(SMOKE_DIR / script), *args],
        capture_output=True, text=True, env=env, timeout=90, cwd=REPO_ROOT,
    )
    out = res.stdout + res.stderr
    assert PASSWORD not in out and SMOKE_ID not in out and "fake-cookie-911" not in out
    assert "Traceback" not in out, out
    return res


@pytest.mark.parametrize("script", CLIENT_FILES)
def test_c3_each_client_starts_its_own_lab_and_ends_it_after_a_failed_step(manager, script):
    srv, base = manager
    res = _client(script, base)
    assert res.returncode == 1, res.stdout + res.stderr
    assert res.stdout.splitlines() == [f"ok start {srv.sid}"]
    assert res.stderr.strip().startswith("smoke failed: terminal: terminal websocket failed")
    started = [body for path, body in srv.calls if path == "/api/sessions"]
    assert len(started) == 1 and f'"{LABS[script]}"' in started[0], started
    assert [p for p, _ in srv.calls].count(f"/api/sessions/{srv.sid}/end") == 1, srv.calls


@pytest.mark.parametrize("script", CLIENT_FILES)
@pytest.mark.parametrize(
    ("mode", "line"),
    [
        ("login_refused", "smoke failed: login: login failed (http 401)"),
        ("start_refused", "smoke failed: start: starting the lab failed (http 500)"),
    ],
)
def test_c3_both_clients_report_login_and_start_failures_the_same_way(manager, script, mode, line):
    srv, base = manager
    srv.mode = mode
    res = _client(script, base)
    assert res.returncode == 1
    assert res.stderr.strip() == line
    assert res.stdout == ""
    assert not [p for p, _ in srv.calls if p.endswith("/end")], srv.calls


@pytest.mark.parametrize("script", CLIENT_FILES)
def test_c3_each_client_keeps_its_own_usage_line_and_environment_checks(manager, script):
    """A shared `main` must still name the script that was run."""
    srv, base = manager
    usage = _client(script, base, "extra")
    assert usage.returncode == 2 and f"usage: {script} " in usage.stderr, usage.stderr
    missing = _client(script, base, SMOKE_PASSWORD="")
    assert missing.returncode == 2 and "SMOKE_PASSWORD is not set" in missing.stderr
    bad = _client(script, base, SMOKE_TIMEOUT="soon")
    assert bad.returncode == 2 and "SMOKE_TIMEOUT must be a number" in bad.stderr
    assert srv.calls == []


# ================================================================ criterion 4: "method" explained


def _first_paragraph_with(path: Path, word: str) -> str:
    """The prose paragraph (code blocks and headings left out) that uses `word` first."""
    body = re.sub(r"^```.*?^```", "", text(path), flags=re.M | re.S)
    for paragraph in re.split(r"\n\s*\n", body):
        paragraph = paragraph.strip().replace("`", "").replace("*", "")
        if not paragraph.startswith("#") and re.search(word, paragraph, re.I):
            return " ".join(paragraph.split())
    raise AssertionError(f"{path.name} never uses the word")


def _explains(paragraph: str, patterns: list[str]) -> bool:
    return any(
        len(sentence.split()) >= 6 and any(re.search(p, sentence, re.I) for p in patterns)
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph)
    )


EN_EXPLAINS = [
    r"\bmethod (is|means)\b",  # "A method is ..."
    r"\bcalled (a )?method\b",  # "... is called a method"
    r"\bmethod ?[,:(] ?(that is,? |which is )?(a|an) \w+",  # "a method, a named ..."
    r"\bmethod, which is\b",
]
HE_TERM = r"(?:שיטה|מתודה)"
HE_EXPLAINS = [
    HE_TERM + r" (\([^)]*\) )?(היא|הוא|זה|זו|זאת|פירושה)\b",  # "מתודה היא ..."
    HE_TERM + r" ?(\([^)]*\) ?)?(:|, ?כלומר)",  # "שיטה, כלומר ..."
    r"נקרא(ת)? (ה?)" + HE_TERM,  # "... נקרא שיטה"
    HE_TERM + r" ?\((\S+ ){2,}\S+\)",  # "שיטה (קטע קוד עם שם)"
]


def test_c4_the_english_theory_explains_method_where_it_is_first_used():
    """The paragraph with the first "method" has a sentence (6 words or more) that defines it:
    "A method is ...", "... is called a method", or "a method, a ..." / "a method (a ...)".
    """
    paragraph = _first_paragraph_with(LAB_DIR / "theory.en.md", r"\bmethods?\b")
    assert _explains(paragraph, EN_EXPLAINS), f"no plain explanation of 'method' in: {paragraph}"


def test_c4_the_hebrew_theory_explains_the_method_term_where_it_is_first_used():
    """The paragraph with the first "שיטה" or "מתודה" has a sentence (6 words or more) that
    defines it: "מתודה היא ...", "שיטה, כלומר ...", "... נקרא שיטה" or "שיטה (three words or more)".
    """
    paragraph = _first_paragraph_with(LAB_DIR / "theory.he.md", HE_TERM)
    assert _explains(paragraph, HE_EXPLAINS), f"no plain explanation of the term in: {paragraph}"
