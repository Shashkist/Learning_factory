"""Acceptance tests for issue #690: lab content "REST APIs with curl: a local service, JSON, status codes and API keys" (en + he), lesson 26 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/api/api-1/lab.yaml   category dir `api` (a new course dir, next to `python` and
    `networking`; the constant CATEGORY below is the only place that names it), lab id `api-1`.
    module: 3, lesson: 26 (D191 v2 numbering: M3 is 25-33), image: term, sudo: false (explicit key),
    internet: false (offline: no `allow_domains`), status: published (D191), time_limit_min between 30
    and 60, 6 to 10 tasks.

The provided local API (a Flask app; the image holds only Flask, so setup.sh creates the app itself)
    Code: /opt/lab-api/app.py (root-owned), started by the student with
        `python3 /opt/lab-api/app.py`
    (task 01 shows exactly this command; it runs in the foreground, the student backgrounds it with `&`
    or uses a second terminal). Debug mode and the reloader are off: exactly ONE process per start.
    It listens on 127.0.0.1 port 5000 and nowhere else (CLAUDE.md rule 8: it is reachable only inside
    the container), runs as `student`, and keeps its data in memory. Base URL: http://127.0.0.1:5000
    The data starts the same way on every start of the process (the ids are fixed) with randomness the
    student can only learn by asking the server:
      GET  /items        200 {"items": [{"id": 1, "name": ..., "code": "LAB-xxxxxxxx"}, ...ids 1, 2, 3]}
                         in id order; `code` is `LAB-` + 8 lowercase hex digits, new on every start.
      GET  /items/<id>   200 the item, or 404 {"error": ...}
      POST /items        body {"name": "..."} with Content-Type application/json: 201 and the created
                         item {"id", "name", ...}. A new id is a number from 100 up, and the first new
                         id of a start is random (so the id is only known from the response).
      PUT  /items/<id>   JSON {"name": "..."}: 200 and the updated item (same id); 404 for a missing id.
      DELETE /items/<id> 204 with an empty body; 404 when it is already gone.
      A POST or PUT whose Content-Type is missing or is not application/json: 415 (THE TRAP, D191),
      and nothing changes on the server.
      GET  /secure       401 without the header `X-API-Key: lab-key-123` (or with another key); with the
                         header 200 and JSON {"token": "TOK-xxxxxxxx", ...}: `TOK-` + 8 lowercase hex,
                         new on every start, the same on every call within one start.
      `lab-key-123` is a fake lab value (D191).

Tasks (ids and order are fixed; kind in brackets). Setup of every task runs as root, exits 0, is
self-contained and idempotent, and (re)creates /opt/lab-api if it is missing. Setup of 01 STOPS the API
(nothing listens on port 5000; the student starts it). Setup of every other hands-on task (re)starts
the API as `student` with fresh data (new codes, new token), so exactly one API process listens, then
creates the task's own starting state. The student files below live in /home/student.

    01-start-api      [hands-on]  The student starts the API and saves the reply of `GET /items` into
                                  ~/items.txt. Checks: (1) the lab API (the /opt/lab-api/app.py process,
                                  not any other server) answers on 127.0.0.1:5000, (2) ~/items.txt holds
                                  JSON that equals the live reply of GET /items (whitespace and layout do
                                  not matter; headers, an old run's codes, hand-made JSON fail).
    02-missing-item   [hands-on]  Setup leaves ~/missing-id.txt: a number from 7000 to 7999 that no item has
                                  (random per setup). The student writes the status code of
                                  `GET /items/<that id>` into ~/missing-code.txt. Checks: (1) the API
                                  answers, (2) the file holds exactly the code the server gives for that
                                  id, 404 (surrounding whitespace is fine; a status line, 200 or an empty
                                  file fail).
    03-post-json      [hands-on]  THE TRAP (D191). The student POSTs a new item named `tea-mug` with a JSON
                                  body to /items and saves the id that the server gave into ~/new-id.txt.
                                  The task text (en and he) does not mention Content-Type, application/json
                                  or 415: the first `curl -d` sends a form content type and the server
                                  answers 415. The failing hint names `Content-Type: application/json`
                                  and solution.en.md explains the 415. Checks: (1) an item named `tea-mug`
                                  exists on the server, (2) ~/new-id.txt holds the id of an item named
                                  `tea-mug`.
    04-quiz-201-200   [quiz]      what a successful POST that creates something answers: right option is
                                  `201 Created`; the options include 200, 204 and 202.
    05-put-item       [hands-on]  Setup creates, through the API, an item named `old-mug` and writes its id
                                  into ~/item-id.txt. The student renames it to `renamed-mug` with PUT.
                                  Checks: (1) the item with that id still exists, (2) its name is
                                  `renamed-mug`, (3) no other item than that one has the name `renamed-mug`
                                  (a POST of a new item is not an update).
    06-delete-item    [hands-on]  Setup creates an item named `scrap` and writes its id into
                                  ~/delete-id.txt (the check keeps its own copy of the id outside the
                                  student's home). The student DELETEs it and writes the status code that
                                  the server answered (204) into ~/delete-code.txt. Checks: (1) the item
                                  is gone from the server, (2) the three seed items (ids 1, 2, 3) are still
                                  there, (3) ~/delete-code.txt holds 204.
    07-secure-key     [hands-on]  The student calls /secure first without the header and then with
                                  `X-API-Key: lab-key-123`. ~/secure-codes.txt holds the two status codes,
                                  one per line, in that order (401 then 200). ~/secure.json holds the body
                                  of the call that worked. Checks: (1) the two codes, (2) ~/secure.json is
                                  JSON whose `token` is the live token of /secure.
    08-jq-field       [hands-on]  The student extracts the `code` of the first item of `GET /items` with
                                  `jq` into ~/first-code.txt, the bare value without quotes. Checks: (1) the
                                  file is not empty, (2) it holds the live code of item 1 and nothing else
                                  (the JSON string with its quotes fails and the hint points at jq -r).

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md (the validator's files), setup.sh, check.sh and the exam-only `solution.sh` (the
    commands that solve the task, run as `student` through a login shell; for 01 it starts the API in
    the background so that it outlives the command). The validator and loader ignore it. All .sh
    files: LF endings, `#!/bin/sh` or `#!/bin/bash` (or `/usr/bin/env`) shebang, mode 0755 in git.
    The task texts show the exact names in code spans in both languages (see TEXT_PINS). The quiz
    lives in lab.yaml (`kind: quiz`, question, options, `correct` index), both languages.

check.sh protocol (spec section 7, asserted exactly): runs as root (no capabilities beyond SETUID and
    SETGID), finishes in under 20 s even when the API hangs (every curl bounded), prints `PASS <n>` or
    `FAIL <n> <hint>` per checklist item (N >= 2), exactly one such line per item, exit 0 only when
    all pass, every FAIL line carries a non-empty hint of at most 300 characters, printable only.
    The checks look at server state and files, never at the commands typed, never change the server
    data, never follow a student file that is a symlink, a FIFO or a huge file into a hang or a leak,
    and pass student text into a hint only through printf '%s'.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags (the #12
exam's `machine` fixture; no network at all). Students and ids are fake. No real student data.
"""
# ruff: noqa: F811, E501
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest
from test_issue_12_linux_1 import (  # noqa: F401  (fixtures are used by name)
    _as_root,
    _docker,
    _text,
    docker_available,
    image,
    machine,
    runtime_flag,
)

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
CONTENT_ROOT = REPO_ROOT / "labs" / "content"
CATEGORY = "api"
LAB_DIR = CONTENT_ROOT / CATEGORY / "api-1"
LAB_ID = "api-1"
LAB_KEY = f"{CATEGORY}/api-1"

TASKS = [
    ("01-start-api", "hands-on"),
    ("02-missing-item", "hands-on"),
    ("03-post-json", "hands-on"),
    ("04-quiz-201-200", "quiz"),
    ("05-put-item", "hands-on"),
    ("06-delete-item", "hands-on"),
    ("07-secure-key", "hands-on"),
    ("08-jq-field", "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
# exact names and values that the en and he task texts show in code spans
TEXT_PINS = {
    "01-start-api": ["python3 /opt/lab-api/app.py", "http://127.0.0.1:5000/items", "~/items.txt"],
    "02-missing-item": ["~/missing-id.txt", "~/missing-code.txt", "http://127.0.0.1:5000/items/"],
    "03-post-json": ["POST", "tea-mug", "~/new-id.txt", "http://127.0.0.1:5000/items"],
    "05-put-item": ["PUT", "~/item-id.txt", "renamed-mug"],
    "06-delete-item": ["DELETE", "~/delete-id.txt", "~/delete-code.txt"],
    "07-secure-key": ["X-API-Key: lab-key-123", "/secure", "~/secure-codes.txt", "~/secure.json"],
    "08-jq-field": ["jq", "~/first-code.txt", "/items"],
}
# the files the student writes; setup removes them (relative to the home folder)
STUDENT_FILES = {
    "01-start-api": ["items.txt"],
    "02-missing-item": ["missing-code.txt"],
    "03-post-json": ["new-id.txt"],
    "06-delete-item": ["delete-code.txt"],
    "07-secure-key": ["secure-codes.txt", "secure.json"],
    "08-jq-field": ["first-code.txt"],
}
# the files that setup gives
GIVEN_FILES = {
    "02-missing-item": ["missing-id.txt"],
    "05-put-item": ["item-id.txt"],
    "06-delete-item": ["delete-id.txt"],
}
HEBREW = re.compile("[֐-׿]")
HOME = "/home/student"
PORT = 5000
BASE = f"http://127.0.0.1:{PORT}"
KEY = "lab-key-123"
APP = "/opt/lab-api/app.py"


# ---------------------------------------------------------------- helpers


def _load():
    from app.content import load_labs

    return load_labs(CONTENT_ROOT)


def _lab():
    res = _load()
    assert LAB_ID in res.labs, (
        f"lab {LAB_ID} is not loaded; errors: {res.errors.get(LAB_KEY)} (is {LAB_DIR} missing?)"
    )
    return res.labs[LAB_ID]


def _raw():
    import yaml

    path = LAB_DIR / "lab.yaml"
    assert path.is_file(), f"{path} is missing"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _raw_task(task_id: str) -> dict:
    for t in _raw().get("tasks", []):
        if t.get("id") == task_id:
            return t
    raise AssertionError(f"task {task_id} is not in lab.yaml")


def _task(task_id: str):
    return next(t for t in _lab().tasks if t.id == task_id)


def _task_dir(task_id: str) -> Path:
    d = LAB_DIR / "tasks" / task_id
    assert d.is_dir(), f"{d} is missing"
    return d


def _all_shell_files() -> list[Path]:
    assert LAB_DIR.is_dir(), f"{LAB_DIR} is missing"
    files = sorted(LAB_DIR.rglob("*.sh"))
    assert files, "the lab has no shell files"
    return files


def _code_spans(md: str) -> list[str]:
    fences = re.findall(r"```.*?\n(.*?)```", md, flags=re.S)
    rest = re.sub(r"```.*?```", "", md, flags=re.S)
    return fences + re.findall(r"`([^`\n]+)`", rest)


def _n_items(task_id: str) -> int:
    return len(_task(task_id).checklist)


def _others(task):
    return [o["en"] for i, o in enumerate(task.options) if i != task.correct]


# ---------------------------------------------------------------- non-docker: validator and shape


def test_validator_accepts_the_lab_with_no_errors():
    res = _load()
    assert LAB_KEY not in res.errors, res.errors.get(LAB_KEY)
    assert LAB_ID in res.labs, f"{LAB_ID} not loaded; all errors: {res.errors}"


def test_lab_is_module_3_lesson_26_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (3, 26)
    assert lab.image == "term"
    assert lab.path.name == LAB_ID
    assert lab.path.parent.name == CATEGORY


def test_status_is_published():
    assert _lab().status == "published"
    assert _raw().get("status") == "published"


def test_sudo_is_false_explicitly_and_internet_is_off():
    raw = _raw()
    assert raw.get("sudo") is False, "lab.yaml must say `sudo: false`"
    assert _lab().sudo is False
    assert raw.get("internet") is False, "lab.yaml must say `internet: false` (offline)"
    assert not raw.get("allow_domains", [])


def test_time_limit_is_about_45_minutes():
    assert 30 <= _lab().time_limit_min <= 60


def test_task_order_and_kinds_match_the_plan():
    got = [(t.id, t.kind) for t in _lab().tasks]
    assert got == TASKS
    assert 6 <= len(got) <= 10


def test_lab_title_and_description_have_en_and_he():
    lab = _lab()
    assert lab.title.get("en", "").strip() and lab.title.get("he", "").strip()
    assert lab.description.get("en", "").strip() and lab.description.get("he", "").strip()
    assert HEBREW.search(lab.title["he"]) and HEBREW.search(lab.description["he"])
    assert not HEBREW.search(lab.title["en"] + lab.description["en"])


@pytest.mark.parametrize("task_id", QUIZ_IDS)
def test_quiz_has_en_and_he_text_with_real_hebrew(task_id):
    task = _task(task_id)
    assert task.question.get("en", "").strip()
    assert HEBREW.search(task.question.get("he", "")), "he question must be in Hebrew script"
    assert not HEBREW.search(task.question["en"])
    assert len(task.options) >= 3
    for opt in task.options:
        assert opt.get("en", "").strip() and opt.get("he", "").strip()
        assert not HEBREW.search(opt["en"])
    assert any(HEBREW.search(o["he"]) for o in task.options), "he options carry Hebrew words"


@pytest.mark.parametrize("task_id", QUIZ_IDS)
def test_quiz_has_one_declared_correct_answer_and_distinct_options(task_id):
    task = _task(task_id)
    raw = _raw_task(task_id)
    assert isinstance(task.correct, int) and 0 <= task.correct < len(task.options)
    assert raw.get("correct") == task.correct and isinstance(raw["correct"], int)
    en = [o["en"].strip() for o in task.options]
    assert len(set(en)) == len(en), "options must be distinct"


def test_201_quiz_right_answer_is_201_created_and_only_that_option_says_it():
    task = _task("04-quiz-201-200")
    q = task.question["en"]
    assert "POST" in q or "creat" in q.lower()
    right = task.options[task.correct]["en"]
    assert re.search(r"\b201\b", right) and re.search(r"created", right, re.I)
    assert not re.search(r"\b201\b", " ".join(_others(task))), "a wrong option also says 201"
    for code in ("200", "204"):
        assert any(re.search(rf"\b{code}\b", o) for o in _others(task)), (
            f"{code} is a plausible wrong option and must be there"
        )
    for opt in task.options:
        assert re.search(r"\b20\d\b", opt["he"]), "he options keep the status code digits"


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_hands_on_checklist_and_texts_are_bilingual(task_id):
    task = _task(task_id)
    assert len(task.checklist) >= 2, "each hands-on task has at least two checklist items"
    for item in task.checklist:
        assert item.get("en", "").strip() and item.get("he", "").strip()
        assert HEBREW.search(item["he"]), f"checklist he must be Hebrew script: {item['he']!r}"
        assert not HEBREW.search(item["en"])
    d = _task_dir(task_id)
    for name in ("task.he.md", "solution.he.md"):
        assert HEBREW.search(_text(d / name)), f"{task_id}/{name} has no Hebrew"
    for name in ("task.en.md", "solution.en.md"):
        assert not HEBREW.search(_text(d / name)), f"{task_id}/{name} contains Hebrew"
        assert _text(d / name).strip()


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_commands_stay_in_latin_inside_hebrew_text(task_id):
    d = _task_dir(task_id)
    for name in ("task.he.md", "solution.he.md"):
        spans = _code_spans(_text(d / name))
        assert spans, f"{task_id}/{name} shows no command in a code span"
        for span in spans:
            assert not HEBREW.search(span), f"Hebrew inside a code span in {name}: {span!r}"


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_task_texts_give_the_exact_names_and_values_in_both_languages(task_id):
    d = _task_dir(task_id)
    for name in ("task.en.md", "task.he.md"):
        spans = "\n".join(_code_spans(_text(d / name)))
        for pin in TEXT_PINS[task_id]:
            assert pin in spans, f"{task_id}/{name} does not show `{pin}` in a code span"


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_hands_on_task_directory_has_every_file(task_id):
    d = _task_dir(task_id)
    for name in (
        "task.en.md", "task.he.md", "solution.en.md", "solution.he.md",
        "setup.sh", "check.sh", "solution.sh",
    ):
        assert (d / name).is_file(), f"{task_id}/{name} is missing"


def test_every_shell_file_has_lf_endings_and_a_shebang():
    for path in _all_shell_files():
        raw = path.read_bytes()
        assert b"\r" not in raw, f"{path} has CR characters (needs LF endings)"
        first = raw.split(b"\n", 1)[0].decode("utf-8", "replace")
        assert re.fullmatch(r"#!\s*(/bin/(ba)?sh|/usr/bin/env (ba)?sh)\s*", first), (
            f"{path} first line is {first!r}"
        )
        assert raw.endswith(b"\n"), f"{path} lacks a final newline"


def test_shell_files_are_executable():
    import os

    for path in _all_shell_files():
        rel = path.relative_to(REPO_ROOT).as_posix()
        out = subprocess.run(
            ["git", "ls-files", "-s", "--", rel], cwd=REPO_ROOT, capture_output=True, text=True
        ).stdout.strip()
        if out:
            assert out.split()[0] == "100755", f"{rel} is tracked with mode {out.split()[0]}"
        elif sys.platform != "win32":
            assert os.access(path, os.X_OK), f"{rel} is not executable"


def test_solution_sh_is_ignored_by_the_loader_and_never_exposed():
    lab = _lab()
    assert "solution.sh" not in repr(lab) + repr(lab.tasks)
    for t in lab.tasks:
        for value in vars(t).values():
            assert "solution.sh" not in repr(value)
    from app.content import SCRIPTS, TASK_FILES

    assert "solution.sh" not in (*SCRIPTS, *TASK_FILES)
    assert LAB_KEY not in _load().errors


def test_solution_sh_exists_only_in_hands_on_task_dirs():
    assert LAB_DIR.is_dir(), f"{LAB_DIR} is missing"
    assert {p.parent.name for p in LAB_DIR.rglob("solution.sh")} == set(HANDS_ON_IDS)


def test_the_trap_is_not_given_away_in_the_task_text_but_explained_in_the_solution():
    d = _task_dir("03-post-json")
    for name in ("task.en.md", "task.he.md"):
        text = _text(d / name).lower()
        for word in ("content-type", "application/json", "415", "unsupported media"):
            assert word not in text, f"{name} must not give away the trap (it says {word!r})"
    sol = _text(d / "solution.en.md")
    assert "415" in sol, "solution 03 must explain the 415 answer"
    assert "Content-Type: application/json" in sol, "solution 03 must show the right header"
    he = _text(d / "solution.he.md")
    assert "415" in he and "Content-Type" in he


def test_the_secure_task_uses_the_fake_lab_key_only():
    for name in ("task.en.md", "task.he.md", "solution.en.md", "solution.he.md"):
        text = _text(_task_dir("07-secure-key") / name)
        assert KEY in text, f"{name} must show the key {KEY}"
    for path in LAB_DIR.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            assert not re.search(r"(?i)\b(sk-[a-z0-9]{10,}|AKIA[0-9A-Z]{12,}|ghp_[A-Za-z0-9]{20,})", text), (
                f"{path} holds a real looking secret"
            )


def test_check_scripts_look_at_state_not_at_the_shell_history():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "bash_history" not in code and not re.search(r"\bhistory\b", code), (
            f"check.sh of {task_id} reads the shell history"
        )


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_scripts_bound_every_curl(task_id):
    code = _text(_task_dir(task_id) / "check.sh")
    if re.search(r"\bcurl\b", code):
        assert re.search(r"(-m\s*\d|--max-time|\btimeout\b)", code), (
            f"check.sh of {task_id} calls curl without a time bound"
        )


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_student_text_in_hints_goes_through_printf_s(task_id):
    code = _text(_task_dir(task_id) / "check.sh")
    assert "printf '%s'" in code or 'printf "%s"' in code or "printf '%s " in code, (
        f"check.sh of {task_id} never uses printf '%s'; a hint must not take student text as a format"
    )


def test_task_setups_never_use_sudo_and_no_script_reaches_the_internet():
    for path in _all_shell_files():
        code = path.read_text(encoding="utf-8")
        if path.name == "setup.sh":
            assert "sudo " not in code, f"{path.name} in {path.parent.name} runs as root and needs no sudo"
        for host in re.findall(r"https?://([^/\s:'\"]+)", code):
            assert host in {"127.0.0.1", "localhost"}, f"{path} reaches {host}"
        assert not re.search(r"\b(pip3? install|apt(-get)? (install|update)|git clone|wget)\b", code), (
            f"{path} installs or downloads something (the lab is offline)"
        )


def test_no_real_student_data_in_the_lab():
    assert LAB_DIR.is_dir(), f"{LAB_DIR} is missing"
    for path in LAB_DIR.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert not re.search(r"\b\d{9}\b", text), f"{path} holds a 9-digit number (an ID?)"
        for addr in re.findall(r"[\w.+-]+@([\w-]+\.[\w.-]+)", text):
            assert addr.lower() in {"example.com", "example.org", "example.net"}, (
                f"{path} holds an e-mail address at {addr}"
            )


# ---------------------------------------------------------------- docker helpers

_LISTENERS = r"""
import sys
port = int(sys.argv[1])
out = []
for f in ("/proc/net/tcp", "/proc/net/tcp6"):
    try:
        lines = open(f).read().splitlines()[1:]
    except OSError:
        continue
    for line in lines:
        p = line.split()
        addr, prt = p[1].rsplit(":", 1)
        if p[3] == "0A" and int(prt, 16) == port:
            out.append((addr, int(p[7])))
for a, u in sorted(out):
    print(a, u)
"""

# Runs as `student` (root in a lab container has no CAP_KILL and cannot signal it, D200).
_API_PROCS = r"""
import os, signal, sys, time
me = os.getpid()
mode = sys.argv[1]


def procs():
    found = []
    for pid in [d for d in os.listdir("/proc") if d.isdigit()]:
        try:
            cmd = open(f"/proc/{pid}/cmdline").read().replace("\0", " ")
            state = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[0]
        except OSError:
            continue
        if int(pid) != me and "python" in cmd and "/opt/lab-api/app.py" in cmd and state != "Z":
            found.append(int(pid))
    return found


if mode == "count":
    print(len(procs()))
else:
    sig = signal.SIGSTOP if mode == "stop" else signal.SIGKILL
    deadline = time.time() + 8
    while procs() and time.time() < deadline:
        for pid in procs():
            try:
                os.kill(pid, sig)
            except OSError:
                pass
        if mode == "stop":
            break
        time.sleep(0.2)
"""


def _student(machine: str, code: str, timeout: int = 90):
    """Run shell code as `student` through a login shell (as the terminal does)."""
    return _docker(
        "exec", "-i", machine, "su", "-", "student", "-c", "bash -s",
        check=False, timeout=timeout, stdin=code,
    )


def _root(machine: str, code: str, timeout: int = 60):
    return _docker("exec", "-i", machine, "sh", "-s", check=False, timeout=timeout, stdin=code)


def _try(machine: str, code: str):
    """Student commands that the test itself needs to succeed."""
    r = _student(machine, "set -e\n" + code)
    assert r.returncode == 0, f"student commands failed: {code!r}\n{r.stdout}\n{r.stderr}"
    return r


def _setup(machine: str, task_id: str):
    res = _as_root(machine, _task_dir(task_id) / "setup.sh")
    assert res.returncode == 0, f"setup.sh of {task_id} failed ({res.returncode}): {res.stderr}"
    return res


def _solve(machine: str, task_id: str):
    sol = _student(machine, _text(_task_dir(task_id) / "solution.sh"))
    assert sol.returncode == 0, f"solution.sh of {task_id} failed: {sol.stdout}\n{sol.stderr}"


def _check(machine: str, task_id: str):
    from app.content import parse_check_output

    start = time.time()
    res = _as_root(machine, _task_dir(task_id) / "check.sh", timeout=60)
    assert time.time() - start < 20, "check.sh took longer than the 20 s limit"
    return res, parse_check_output(res.stdout, res.returncode, _n_items(task_id))


def _assert_protocol_lines(res, task_id: str, where: str):
    """Exactly one PASS/FAIL line per checklist item, whatever the student's files held."""
    n = _n_items(task_id)
    lines = [ln for ln in res.stdout.splitlines() if re.match(r"(PASS|FAIL)\b", ln)]
    nums = [int(m.group(1)) for ln in lines if (m := re.match(r"(?:PASS|FAIL) (\d+)\b", ln))]
    assert sorted(nums) == list(range(1, n + 1)) and len(lines) == n, (
        f"{task_id}: expected exactly one protocol line per item 1..{n} {where}:\n{res.stdout[:2000]}"
    )


def _assert_failing_with_hints(machine: str, task_id: str, where: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert res.returncode != 0, f"{task_id}: check.sh exits 0 {where}:\n{res.stdout[:2000]}"
    assert not parsed.passed
    assert set(parsed.items) == set(range(1, n + 1)), (
        f"{task_id}: expected one PASS/FAIL line for each of items 1..{n} {where}:\n{res.stdout[:2000]}"
    )
    _assert_protocol_lines(res, task_id, where)
    failing = [i for i, it in parsed.items.items() if not it.passed]
    assert failing, f"{task_id}: no FAIL line {where}:\n{res.stdout[:2000]}"
    for i in failing:
        hint = parsed.items[i].hint
        assert hint, f"{task_id}: FAIL {i} has no hint {where}:\n{res.stdout[:2000]}"
        assert len(hint) <= 300, f"{task_id}: the hint of FAIL {i} has {len(hint)} characters (max 300)"
        assert hint.isprintable(), f"{task_id}: the hint of FAIL {i} holds a non-printable character: {hint!r}"
    for line in res.stdout.splitlines():
        if line.startswith("FAIL"):
            assert re.fullmatch(r"FAIL \d+ \S.*", line.strip()), f"bad FAIL line: {line!r}"
    return res, parsed


def _assert_passing(machine: str, task_id: str, what: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert set(parsed.items) == set(range(1, n + 1)), res.stdout[:2000]
    assert "FAIL" not in res.stdout, f"{task_id}: {what} was refused:\n{res.stdout[:2000]}"
    assert res.returncode == 0 and parsed.passed, f"{task_id}: {what}:\n{res.stdout[:2000]}"


def _hints(parsed) -> str:
    return " | ".join(it.hint for it in parsed.items.values() if not it.passed)


def _near_miss(machine, task_id, code, why):
    """Fresh state of the task, then a plausible wrong attempt: the check must refuse it."""
    _setup(machine, task_id)
    _try(machine, code)
    return _assert_failing_with_hints(machine, task_id, f"for {why}")


def _alternative(machine, task_id, code, why):
    _setup(machine, task_id)
    _try(machine, code)
    _assert_passing(machine, task_id, why)


# the API, seen from the student's side

START_API = (
    f"setsid nohup python3 {APP} >/tmp/api-690.out 2>&1 </dev/null &\n"
    f"for i in $(seq 1 60); do curl -s -m 1 -o /dev/null {BASE}/items && break; sleep 0.25; done\n"
)


def _api(machine: str, method: str, path: str, body: str | None = None, headers: tuple = ()):
    """One request as `student`; returns (status code, body text)."""
    cmd = ["curl", "-s", "-m", "5", "-X", method, "-w", "\n%{http_code}"]
    for h in headers:
        cmd += ["-H", h]
    if body is not None:
        cmd += ["-d", body]
    cmd.append(BASE + path)
    res = _docker("exec", "-u", "student", machine, *cmd, check=False, timeout=60)
    head, _, code = res.stdout.rpartition("\n")
    return int(code or 0), head


JSON_H = ("Content-Type: application/json",)


def _items(machine: str) -> list[dict]:
    code, body = _api(machine, "GET", "/items")
    assert code == 200, f"GET /items answered {code}: {body}"
    return json.loads(body)["items"]


def _token(machine: str) -> str:
    code, body = _api(machine, "GET", "/secure", headers=(f"X-API-Key: {KEY}",))
    assert code == 200, f"GET /secure with the key answered {code}: {body}"
    return json.loads(body)["token"]


def _post(machine: str, name: str) -> dict:
    code, body = _api(machine, "POST", "/items", json.dumps({"name": name}), JSON_H)
    assert code == 201, f"POST answered {code}: {body}"
    return json.loads(body)


def _listeners(machine: str, port: int) -> list[tuple[str, int]]:
    """(hex address, uid) of the listening sockets on a TCP port, read from /proc/net."""
    res = _docker("exec", "-i", machine, "python3", "-", str(port), check=False, timeout=60, stdin=_LISTENERS)
    return [(a, int(u)) for a, u in (line.split() for line in res.stdout.splitlines())]


def _api_procs(machine: str, mode: str = "count") -> int:
    res = _docker(
        "exec", "-u", "student", "-i", machine, "python3", "-", mode,
        check=False, timeout=60, stdin=_API_PROCS,
    )
    return int(res.stdout.strip() or "0") if mode == "count" else 0


def _stop_api(machine: str):
    _api_procs(machine, "kill")
    time.sleep(0.3)


def _home_file(machine: str, name: str) -> str:
    return _root(machine, f"cat {HOME}/{name}").stdout


def _exists(machine: str, path: str) -> bool:
    return _root(machine, f"test -e {path} -o -L {path}").returncode == 0


# ---------------------------------------------------------------- docker: the provided API


@pytest.mark.docker
def test_setup_creates_the_api_itself_even_when_it_was_removed(machine):
    _root(machine, "rm -rf /opt/lab-api")
    _setup(machine, "02-missing-item")
    assert _exists(machine, APP), f"{APP} was not created by setup"
    src = _root(machine, f"cat {APP}").stdout
    assert re.search(r"\bflask\b", src, re.I), "the API is a Flask app"
    assert _root(machine, f"stat -c %U {APP}").stdout.strip() == "root", "the API code is root-owned"
    assert _items(machine), "the API answers after a setup that had to create it"


@pytest.mark.docker
def test_api_listens_on_loopback_only_as_student_in_one_process(machine):
    _setup(machine, "02-missing-item")
    uid = int(_root(machine, "id -u student").stdout.strip())
    socks = _listeners(machine, PORT)
    assert socks, f"nothing listens on port {PORT}"
    assert all(addr == "0100007F" for addr, _ in socks), f"the API must listen on 127.0.0.1 only: {socks}"
    assert all(u == uid for _, u in socks), f"the API must run as student: {socks}"
    assert _api_procs(machine) == 1, "debug mode or the reloader started a second process"


@pytest.mark.docker
def test_get_items_gives_three_seed_items_with_random_codes(machine):
    _setup(machine, "02-missing-item")
    items = _items(machine)
    assert [i["id"] for i in items] == [1, 2, 3]
    for item in items:
        assert isinstance(item["name"], str) and item["name"]
        assert re.fullmatch(r"LAB-[0-9a-f]{8}", item["code"]), item
    assert len({i["code"] for i in items}) == 3
    first = [i["code"] for i in items]
    _setup(machine, "02-missing-item")
    assert [i["code"] for i in _items(machine)] != first, "the codes must be new on every start"


@pytest.mark.docker
def test_get_one_item_and_a_missing_item(machine):
    _setup(machine, "02-missing-item")
    code, body = _api(machine, "GET", "/items/1")
    assert code == 200 and json.loads(body) == _items(machine)[0]
    code, body = _api(machine, "GET", "/items/424242")
    assert code == 404
    assert isinstance(json.loads(body), dict) and "error" in json.loads(body)


@pytest.mark.docker
def test_post_with_json_creates_201_with_a_random_new_id(machine):
    _setup(machine, "02-missing-item")
    a = _post(machine, "probe-a")
    b = _post(machine, "probe-b")
    assert a["name"] == "probe-a" and isinstance(a["id"], int) and a["id"] >= 100
    assert b["id"] > a["id"]
    assert [i["name"] for i in _items(machine)][-2:] == ["probe-a", "probe-b"]


@pytest.mark.docker
@pytest.mark.parametrize("method", ["POST", "PUT"])
@pytest.mark.parametrize(
    "headers",
    [("Content-Type:",), ("Content-Type: application/x-www-form-urlencoded",), ("Content-Type: text/plain",)],
    ids=["no-content-type", "form", "text-plain"],
)
def test_the_trap_a_missing_or_wrong_content_type_gets_415_and_changes_nothing(machine, method, headers):
    _setup(machine, "02-missing-item")
    before = _items(machine)
    path = "/items" if method == "POST" else "/items/1"
    code, body = _api(machine, method, path, '{"name": "sneaky"}', headers)
    assert code == 415, f"{method} {path} with {headers} answered {code}: {body}"
    assert _items(machine) == before


@pytest.mark.docker
def test_put_updates_in_place_and_delete_answers_204_then_404(machine):
    _setup(machine, "02-missing-item")
    new = _post(machine, "to-change")
    code, body = _api(machine, "PUT", f"/items/{new['id']}", '{"name": "changed"}', JSON_H)
    assert code == 200 and json.loads(body)["name"] == "changed" and json.loads(body)["id"] == new["id"]
    assert _api(machine, "PUT", "/items/424242", '{"name": "x"}', JSON_H)[0] == 404
    code, body = _api(machine, "DELETE", f"/items/{new['id']}")
    assert code == 204 and body == ""
    assert _api(machine, "DELETE", f"/items/{new['id']}")[0] == 404
    assert _api(machine, "GET", f"/items/{new['id']}")[0] == 404


@pytest.mark.docker
def test_secure_needs_the_fake_key_and_has_a_token_that_is_new_on_every_start(machine):
    _setup(machine, "02-missing-item")
    assert _api(machine, "GET", "/secure")[0] == 401
    assert _api(machine, "GET", "/secure", headers=("X-API-Key: lab-key-124",))[0] == 401
    assert _api(machine, "GET", "/secure", headers=("X-API-Key:",))[0] == 401
    token = _token(machine)
    assert re.fullmatch(r"TOK-[0-9a-f]{8}", token)
    assert _token(machine) == token, "the token is stable within one start"
    _setup(machine, "02-missing-item")
    assert _token(machine) != token, "the token must be new on every start"


@pytest.mark.docker
def test_the_api_needs_no_network(machine):
    """The fixture has no network at all; the lab works on loopback alone."""
    _setup(machine, "07-secure-key")
    assert _token(machine)
    res = _root(machine, "ip -4 -o addr show scope global | wc -l")
    assert res.stdout.strip() == "0", "the exam machine must have no network (isolation)"


# ---------------------------------------------------------------- docker: every task


@pytest.mark.docker
def test_setup_of_01_stops_the_api_and_clears_the_file_and_other_setups_start_it(machine):
    _setup(machine, "02-missing-item")
    assert _api_procs(machine) == 1
    _try(machine, "echo stale > ~/items.txt")
    _setup(machine, "01-start-api")
    assert _api_procs(machine) == 0 and not _listeners(machine, PORT), "setup 01 leaves the API stopped"
    assert not _exists(machine, f"{HOME}/items.txt")
    assert _exists(machine, APP), "setup 01 still provides /opt/lab-api for the student to start"
    for task_id in HANDS_ON_IDS[1:]:
        _setup(machine, task_id)
        assert _api_procs(machine) == 1 and _listeners(machine, PORT), f"setup {task_id} leaves one API running"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_gives_the_documented_starting_files_and_removes_the_students(machine, task_id):
    _setup(machine, task_id)
    for name in GIVEN_FILES.get(task_id, []):
        assert _exists(machine, f"{HOME}/{name}"), f"setup of {task_id} must leave ~/{name}"
        owner = _root(machine, f"stat -c %U {HOME}/{name}").stdout.strip()
        assert owner == "student", f"~/{name} must belong to student, not {owner}"
    for name in STUDENT_FILES.get(task_id, []):
        assert not _exists(machine, f"{HOME}/{name}"), f"setup of {task_id} must remove ~/{name}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_fails_with_a_hint_per_failing_item_on_a_fresh_machine(machine, task_id):
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "after setup on a fresh machine")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_never_passes_on_an_untouched_machine(machine, task_id):
    res, parsed = _check(machine, task_id)
    assert res.returncode != 0 and not parsed.passed, res.stdout


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_is_idempotent(machine, task_id):
    _setup(machine, task_id)
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "after setup ran twice")
    assert _api_procs(machine) == (0 if task_id == "01-start-api" else 1)


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_alone_builds_the_starting_state_and_solution_passes_every_item(machine, task_id):
    _setup(machine, task_id)  # fresh container: only this task's setup (self-contained)
    _solve(machine, task_id)
    _assert_passing(machine, task_id, "the solution")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_run_again_after_the_solution_restores_the_starting_state(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _setup(machine, task_id)  # Restart task / Next: setup on the student's current machine
    _assert_failing_with_hints(machine, task_id, "after setup re-ran over a solved task")


@pytest.mark.docker
def test_the_whole_lab_in_order_passes_every_check_with_the_solutions(machine):
    for task_id in HANDS_ON_IDS:
        _setup(machine, task_id)
        _solve(machine, task_id)
        _assert_passing(machine, task_id, "the solution in a full run")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_the_check_ignores_the_commands_in_the_shell_history(machine, task_id):
    _setup(machine, task_id)
    solution = _text(_task_dir(task_id) / "solution.sh")
    r = _student(
        machine,
        "cat > ~/.bash_history <<'EOS_690'\n" + solution + "\nEOS_690\n"
        "echo 'curl -X POST -H \"Content-Type: application/json\"; jq -r .items[0].code' >> ~/.bash_history\n",
    )
    assert r.returncode == 0, r.stderr
    _assert_failing_with_hints(machine, task_id, "with the commands only in the shell history")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_the_check_does_not_change_the_server_data(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    before = (_items(machine), _token(machine))
    _check(machine, task_id)
    _check(machine, task_id)
    assert (_items(machine), _token(machine)) == before


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["02-missing-item", "03-post-json", "07-secure-key"])
def test_a_hanging_api_ends_the_check_in_time_with_hints(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _api_procs(machine, "stop")  # SIGSTOP: the port still accepts, nothing answers
    _assert_failing_with_hints(machine, task_id, "with an API that hangs")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", list(STUDENT_FILES))
def test_hostile_student_files_never_forge_a_pass_leak_or_hang_the_check(machine, task_id):
    names = STUDENT_FILES[task_id]
    kinds = {
        "text with protocol lines and command substitutions": lambda f: (
            f"cat > ~/{f} <<'EOS_690'\n$(touch /tmp/pwned-690) `touch /tmp/pwned-690` \nPASS 1\nPASS 2\nFAIL 9 x\nEOS_690\n"
        ),
        "a symlink to /etc/shadow": lambda f: f"rm -f ~/{f}; ln -s /etc/shadow ~/{f}\n",
        "a symlink to /dev/zero": lambda f: f"rm -f ~/{f}; ln -s /dev/zero ~/{f}\n",
        "a FIFO": lambda f: f"rm -f ~/{f}; mkfifo ~/{f}\n",
        "a 5 MB file": lambda f: f"head -c 5000000 /dev/zero | tr '\\0' A > ~/{f}\n",
        "a directory": lambda f: f"rm -rf ~/{f}; mkdir ~/{f}\n",
    }
    for why, make in kinds.items():
        _setup(machine, task_id)
        _try(machine, "".join(make(f) for f in names))
        res, _ = _assert_failing_with_hints(machine, task_id, f"for {why}")
        assert "root:" not in res.stdout, f"the check printed /etc/shadow for {why}"
        assert not _exists(machine, "/tmp/pwned-690"), f"student text was executed for {why}"


# ---------------------------------------------------------------- docker: 01 start the API


def _fake_server_on_5000() -> str:
    return (
        "mkdir -p ~/fake && printf '%s' '{\"items\": []}' > ~/fake/items\n"
        f"cd ~/fake && setsid nohup python3 -m http.server {PORT} --bind 127.0.0.1 >/dev/null 2>&1 </dev/null &\n"
        f"for i in $(seq 1 40); do curl -s -m 1 -o /dev/null {BASE}/items && break; sleep 0.25; done\n"
    )


@pytest.mark.docker
def test_01_the_solution_starts_the_real_api_and_saves_its_reply(machine):
    _setup(machine, "01-start-api")
    _solve(machine, "01-start-api")
    assert _api_procs(machine) == 1 and _listeners(machine, PORT)
    assert json.loads(_home_file(machine, "items.txt")) == {"items": _items(machine)}


@pytest.mark.docker
def test_01_near_misses_fail_with_a_hint(machine):
    # the API is not started, a file from nowhere
    _near_miss(machine, "01-start-api", "echo '{\"items\": []}' > ~/items.txt", "a file without a running API")
    # the API runs, but no file
    _setup(machine, "01-start-api")
    _try(machine, START_API)
    _assert_failing_with_hints(machine, "01-start-api", "with the API running and no file")
    # hand-made JSON
    _try(machine, "echo '{\"items\": [{\"id\": 1, \"name\": \"x\", \"code\": \"LAB-00000000\"}]}' > ~/items.txt")
    _assert_failing_with_hints(machine, "01-start-api", "for hand-made JSON")
    # the reply with its HTTP headers (curl -i)
    _try(machine, f"curl -si -m 5 {BASE}/items > ~/items.txt")
    _assert_failing_with_hints(machine, "01-start-api", "for the reply with its headers (curl -i)")
    # a look-alike server of the student's own on port 5000
    _setup(machine, "01-start-api")
    _try(machine, _fake_server_on_5000())
    _try(machine, f"curl -s -m 5 {BASE}/items > ~/items.txt")
    _assert_failing_with_hints(machine, "01-start-api", "for a fake server that is not /opt/lab-api")


@pytest.mark.docker
def test_01_a_reply_of_an_earlier_start_and_a_stopped_api_fail(machine):
    _setup(machine, "01-start-api")
    _solve(machine, "01-start-api")
    _assert_passing(machine, "01-start-api", "the solution")
    _setup(machine, "02-missing-item")  # the API restarts with new codes: items.txt is now stale
    _assert_failing_with_hints(machine, "01-start-api", "with the reply of an earlier start")
    _setup(machine, "01-start-api")
    _solve(machine, "01-start-api")
    _stop_api(machine)
    _assert_failing_with_hints(machine, "01-start-api", "with the API stopped after the file was saved")


@pytest.mark.docker
def test_01_equally_correct_alternatives_pass(machine):
    _alternative(
        machine, "01-start-api",
        START_API + f"curl -s -m 5 {BASE}/items | jq . > ~/items.txt",
        "a pretty-printed copy made with jq",
    )
    _alternative(
        machine, "01-start-api",
        START_API + f"curl -s -m 5 {BASE}/items | tr -d '\\n' > ~/items.txt",
        "one line without a trailing newline",
    )
    _alternative(
        machine, "01-start-api",
        START_API + f"curl -s -m 5 {BASE}/items | tee ~/items.txt >/dev/null",
        "saved through tee",
    )


# ---------------------------------------------------------------- docker: 02 a missing item


MISSING_OK = "curl -s -m 5 -o /dev/null -w '%{http_code}' " + BASE + "/items/$(cat ~/missing-id.txt) > ~/missing-code.txt"


@pytest.mark.docker
def test_02_setup_gives_a_random_id_that_the_server_does_not_have(machine):
    _setup(machine, "02-missing-item")
    mid = _home_file(machine, "missing-id.txt").strip()
    assert re.fullmatch(r"7\d{3}", mid), f"~/missing-id.txt must hold a number from 7000 to 7999, got {mid!r}"
    assert _api(machine, "GET", f"/items/{mid}")[0] == 404


@pytest.mark.docker
def test_02_the_solution_leaves_exactly_the_status_code(machine):
    _setup(machine, "02-missing-item")
    _solve(machine, "02-missing-item")
    assert _home_file(machine, "missing-code.txt").strip() == "404"


@pytest.mark.docker
def test_02_wrong_values_fail_with_a_hint(machine):
    attempts = [
        ("the code 200", "echo 200 > ~/missing-code.txt"),
        ("the status line instead of the code", "echo 'HTTP/1.1 404 NOT FOUND' > ~/missing-code.txt"),
        ("the code of an item that exists", f"curl -s -m 5 -o /dev/null -w '%{{http_code}}' {BASE}/items/1 > ~/missing-code.txt"),
        ("the body of the reply", f"curl -s -m 5 {BASE}/items/$(cat ~/missing-id.txt) > ~/missing-code.txt"),
        ("an empty file", ": > ~/missing-code.txt"),
    ]
    for why, code in attempts:
        _near_miss(machine, "02-missing-item", code, why)


@pytest.mark.docker
def test_02_equally_correct_alternatives_pass(machine):
    _alternative(machine, "02-missing-item", MISSING_OK, "-w with no newline")
    _alternative(
        machine, "02-missing-item",
        MISSING_OK.replace("'%{http_code}'", "'%{http_code}\\n'"),
        "-w with a newline",
    )
    _alternative(
        machine, "02-missing-item",
        f"curl -si -m 5 {BASE}/items/$(cat ~/missing-id.txt) | head -n1 | awk '{{print $2}}' > ~/missing-code.txt",
        "the status taken from curl -i",
    )
    _alternative(machine, "02-missing-item", "printf '  404  \\n' > ~/missing-code.txt", "spaces around the value")


# ---------------------------------------------------------------- docker: 03 POST and the 415 trap


POST_OK = "curl -s -m 5 -X POST -H 'Content-Type: application/json' -d '{\"name\": \"tea-mug\"}' " + BASE + "/items"


@pytest.mark.docker
def test_03_the_solution_creates_the_item_and_saves_the_id_the_server_gave(machine):
    _setup(machine, "03-post-json")
    _solve(machine, "03-post-json")
    mugs = [i for i in _items(machine) if i["name"] == "tea-mug"]
    assert len(mugs) == 1
    assert _home_file(machine, "new-id.txt").strip() == str(mugs[0]["id"])
    assert mugs[0]["id"] >= 100


@pytest.mark.docker
def test_03_the_trap_the_first_curl_gets_415_and_the_hint_names_the_header(machine):
    _setup(machine, "03-post-json")
    r = _student(machine, f"curl -s -m 5 -o /dev/null -w '%{{http_code}}' -d '{{\"name\": \"tea-mug\"}}' {BASE}/items")
    assert r.stdout.strip() == "415", f"a plain curl -d must meet the 415 trap, got {r.stdout!r}"
    res, parsed = _assert_failing_with_hints(machine, "03-post-json", "after a POST that got 415")
    assert "content-type" in _hints(parsed).lower(), f"a hint must name Content-Type:\n{res.stdout}"
    assert parsed.items[1].passed is False, "the item (1) must be the failing one"


@pytest.mark.docker
def test_03_wrong_attempts_fail_with_a_hint(machine):
    attempts = [
        ("a text/plain POST (415)", POST_OK.replace("application/json", "text/plain")),
        ("another name", POST_OK.replace("tea-mug", "tea-cup")),
        ("the item but a wrong id in the file", POST_OK + " > /dev/null\necho 1 > ~/new-id.txt"),
        ("the item but no id file", POST_OK + " > /dev/null"),
        ("the item but an empty id file", POST_OK + " > /dev/null\n: > ~/new-id.txt"),
        ("the whole reply in the id file", POST_OK + " > ~/new-id.txt"),
        ("an id of the right shape that no item has", POST_OK + " > /dev/null\necho 123456 > ~/new-id.txt"),
    ]
    for why, code in attempts:
        _near_miss(machine, "03-post-json", code, why)


@pytest.mark.docker
def test_03_equally_correct_alternatives_pass(machine):
    _alternative(
        machine, "03-post-json",
        POST_OK + " | jq -r .id > ~/new-id.txt",
        "jq -r .id",
    )
    _alternative(
        machine, "03-post-json",
        "printf '{\"name\":\"tea-mug\"}' | curl -s -m 5 --request POST --header 'content-type: application/json' --data @- "
        + BASE + "/items | python3 -c 'import json,sys; print(json.load(sys.stdin)[\"id\"], end=\"\")' > ~/new-id.txt",
        "a lowercase header name, data from stdin, no trailing newline",
    )
    _alternative(
        machine, "03-post-json",
        POST_OK + " > /dev/null\n"
        f"curl -s -m 5 {BASE}/items | jq -r '.items[] | select(.name==\"tea-mug\") | .id' | sed 's/^/ /;s/$/ /' > ~/new-id.txt",
        "the id looked up afterwards, with spaces around it",
    )


# ---------------------------------------------------------------- docker: 05 PUT


PUT_OK = (
    "curl -s -m 5 -X PUT -H 'Content-Type: application/json' -d '{\"name\": \"renamed-mug\"}' "
    + BASE + "/items/$(cat ~/item-id.txt)"
)


@pytest.mark.docker
def test_05_setup_creates_the_item_old_mug_on_the_server(machine):
    _setup(machine, "05-put-item")
    iid = int(_home_file(machine, "item-id.txt").strip())
    code, body = _api(machine, "GET", f"/items/{iid}")
    assert code == 200 and json.loads(body)["name"] == "old-mug"


@pytest.mark.docker
def test_05_the_solution_renames_the_item_in_place(machine):
    _setup(machine, "05-put-item")
    _solve(machine, "05-put-item")
    iid = int(_home_file(machine, "item-id.txt").strip())
    assert [i["name"] for i in _items(machine) if i["id"] == iid] == ["renamed-mug"]


@pytest.mark.docker
def test_05_wrong_attempts_fail_with_a_hint(machine):
    attempts = [
        ("a PUT without Content-Type (415)", PUT_OK.replace("-H 'Content-Type: application/json'", "-H 'Content-Type:'")),
        ("another name", PUT_OK.replace("renamed-mug", "renamed-cup")),
        (
            "a POST of a new item instead of a PUT",
            "curl -s -m 5 -X POST -H 'Content-Type: application/json' -d '{\"name\": \"renamed-mug\"}' " + BASE + "/items",
        ),
        ("a PUT to another id", PUT_OK.replace("$(cat ~/item-id.txt)", "1")),
        ("a DELETE instead of a PUT", "curl -s -m 5 -X DELETE " + BASE + "/items/$(cat ~/item-id.txt)"),
        ("nothing at all", "true"),
    ]
    for why, code in attempts:
        _near_miss(machine, "05-put-item", code, why)


@pytest.mark.docker
def test_05_equally_correct_alternatives_pass(machine):
    _alternative(
        machine, "05-put-item",
        "curl -s -m 5 --request PUT --header 'content-type: application/json' --data-raw '{\"name\":\"renamed-mug\"}' "
        + BASE + "/items/$(cat ~/item-id.txt) > /dev/null",
        "--request, a lowercase header, compact JSON",
    )
    _alternative(
        machine, "05-put-item",
        "echo '{\"name\": \"renamed-mug\"}' > /tmp/body.json\n"
        "curl -s -m 5 -X PUT -H 'Content-Type: application/json' -d @/tmp/body.json " + BASE + "/items/$(cat ~/item-id.txt)",
        "the body read from a file",
    )


# ---------------------------------------------------------------- docker: 06 DELETE


@pytest.mark.docker
def test_06_setup_creates_the_item_scrap_on_the_server(machine):
    _setup(machine, "06-delete-item")
    iid = int(_home_file(machine, "delete-id.txt").strip())
    code, body = _api(machine, "GET", f"/items/{iid}")
    assert code == 200 and json.loads(body)["name"] == "scrap"


@pytest.mark.docker
def test_06_the_solution_deletes_it_keeps_the_others_and_reads_204(machine):
    _setup(machine, "06-delete-item")
    _solve(machine, "06-delete-item")
    iid = int(_home_file(machine, "delete-id.txt").strip())
    ids = [i["id"] for i in _items(machine)]
    assert iid not in ids and {1, 2, 3} <= set(ids)
    assert _home_file(machine, "delete-code.txt").strip() == "204"


DELETE_CODE = "curl -s -m 5 -o /dev/null -w '%{http_code}' -X DELETE " + BASE + "/items/$(cat ~/delete-id.txt)"


@pytest.mark.docker
def test_06_wrong_attempts_fail_with_a_hint(machine):
    attempts = [
        ("the code 204 written without deleting", "echo 204 > ~/delete-code.txt"),
        ("the right item deleted but no code", DELETE_CODE + " > /dev/null"),
        ("the right item deleted and the code 200", DELETE_CODE + " > /dev/null\necho 200 > ~/delete-code.txt"),
        (
            "another item deleted (seed item 1) and 204",
            "curl -s -m 5 -X DELETE " + BASE + "/items/1\necho 204 > ~/delete-code.txt",
        ),
        (
            "the id file edited to a seed item, that item deleted and 204",
            "echo 2 > ~/delete-id.txt\n" + DELETE_CODE + " > ~/delete-code.txt",
        ),
        (
            "every item deleted",
            "for i in 1 2 3 $(cat ~/delete-id.txt); do curl -s -m 5 -X DELETE " + BASE + "/items/$i > /dev/null; done\n"
            "echo 204 > ~/delete-code.txt",
        ),
    ]
    for why, code in attempts:
        _near_miss(machine, "06-delete-item", code, why)


@pytest.mark.docker
def test_06_equally_correct_alternatives_pass(machine):
    _alternative(machine, "06-delete-item", DELETE_CODE + " > ~/delete-code.txt", "-w with no newline")
    _alternative(
        machine, "06-delete-item",
        "curl -si -m 5 -X DELETE " + BASE + "/items/$(cat ~/delete-id.txt) | head -n1 | cut -d' ' -f2 > ~/delete-code.txt",
        "the code taken from curl -i",
    )
    _alternative(
        machine, "06-delete-item",
        "ID=$(cat ~/delete-id.txt)\ncurl --silent --request DELETE --write-out '%{http_code}\\n' --output /dev/null "
        + BASE + "/items/$ID > ~/delete-code.txt",
        "long options and a variable",
    )


# ---------------------------------------------------------------- docker: 07 the API key


SECURE_CODES = (
    "curl -s -m 5 -o /dev/null -w '%{http_code}\\n' " + BASE + "/secure > ~/secure-codes.txt\n"
    "curl -s -m 5 -o /dev/null -w '%{http_code}\\n' -H 'X-API-Key: lab-key-123' " + BASE + "/secure >> ~/secure-codes.txt\n"
)
SECURE_JSON = "curl -s -m 5 -H 'X-API-Key: lab-key-123' " + BASE + "/secure > ~/secure.json\n"


@pytest.mark.docker
def test_07_the_solution_leaves_both_codes_and_the_body_with_the_live_token(machine):
    _setup(machine, "07-secure-key")
    _solve(machine, "07-secure-key")
    assert _home_file(machine, "secure-codes.txt").split() == ["401", "200"]
    assert json.loads(_home_file(machine, "secure.json"))["token"] == _token(machine)


@pytest.mark.docker
def test_07_wrong_attempts_fail_with_a_hint(machine):
    attempts = [
        ("only the codes", SECURE_CODES),
        ("only the body", SECURE_JSON),
        ("the codes in the wrong order", SECURE_JSON + "printf '200\\n401\\n' > ~/secure-codes.txt"),
        ("one code only", SECURE_JSON + "echo 200 > ~/secure-codes.txt"),
        (
            "the body of the call without the key",
            SECURE_CODES + "curl -s -m 5 " + BASE + "/secure > ~/secure.json",
        ),
        (
            "the body of a call with a wrong key",
            SECURE_CODES + "curl -s -m 5 -H 'X-API-Key: lab-key-124' " + BASE + "/secure > ~/secure.json",
        ),
        (
            "a made-up token",
            SECURE_CODES + "echo '{\"token\": \"TOK-00000000\"}' > ~/secure.json",
        ),
        ("a body that is not JSON", SECURE_CODES + "echo 'welcome' > ~/secure.json"),
    ]
    for why, code in attempts:
        _, parsed = _near_miss(machine, "07-secure-key", code, why)
        if why == "the body of the call without the key":
            assert "x-api-key" in _hints(parsed).lower(), "the hint must name the X-API-Key header"


@pytest.mark.docker
def test_07_a_body_of_an_earlier_start_fails(machine):
    _setup(machine, "07-secure-key")
    _solve(machine, "07-secure-key")
    _assert_passing(machine, "07-secure-key", "the solution")
    _setup(machine, "08-jq-field")  # a new start of the API: new token
    assert _exists(machine, f"{HOME}/secure.json"), "setup 08 must not touch the files of task 07"
    _assert_failing_with_hints(machine, "07-secure-key", "with the body of an earlier start")


@pytest.mark.docker
def test_07_equally_correct_alternatives_pass(machine):
    _alternative(
        machine, "07-secure-key",
        SECURE_CODES + "curl -s -m 5 -H 'x-api-key: lab-key-123' " + BASE + "/secure | jq . > ~/secure.json",
        "a lowercase header name and a pretty-printed body",
    )
    _alternative(
        machine, "07-secure-key",
        "curl -si -m 5 " + BASE + "/secure | head -n1 | awk '{print $2}' > ~/secure-codes.txt\n"
        "curl -si -m 5 -H 'X-API-Key: lab-key-123' " + BASE + "/secure | head -n1 | awk '{print $2}' >> ~/secure-codes.txt\n"
        "curl -s -m 5 --header 'X-API-Key: lab-key-123' " + BASE + "/secure > ~/secure.json",
        "the codes taken from curl -i",
    )


# ---------------------------------------------------------------- docker: 08 jq


FIRST_CODE = "curl -s -m 5 " + BASE + "/items | jq -r '.items[0].code'"


@pytest.mark.docker
def test_08_the_solution_leaves_the_bare_code_of_item_1(machine):
    _setup(machine, "08-jq-field")
    _solve(machine, "08-jq-field")
    got = _home_file(machine, "first-code.txt").strip()
    assert got == _items(machine)[0]["code"] and re.fullmatch(r"LAB-[0-9a-f]{8}", got)


@pytest.mark.docker
def test_08_wrong_values_fail_with_a_hint(machine):
    attempts = [
        ("the code with its JSON quotes", FIRST_CODE.replace("jq -r", "jq") + " > ~/first-code.txt"),
        ("the code of item 2", FIRST_CODE.replace("[0]", "[1]") + " > ~/first-code.txt"),
        ("the id instead of the code", FIRST_CODE.replace(".code", ".id") + " > ~/first-code.txt"),
        ("the name instead of the code", FIRST_CODE.replace(".code", ".name") + " > ~/first-code.txt"),
        ("the whole reply", f"curl -s -m 5 {BASE}/items > ~/first-code.txt"),
        ("a made-up code", "echo LAB-00000000 > ~/first-code.txt"),
        ("an empty file", ": > ~/first-code.txt"),
    ]
    for why, code in attempts:
        _, parsed = _near_miss(machine, "08-jq-field", code, why)
        if why == "the code with its JSON quotes":
            assert re.search(r"-r\b|raw|quot", _hints(parsed), re.I), "the hint must point at jq -r or the quotes"


@pytest.mark.docker
def test_08_a_code_of_an_earlier_start_fails(machine):
    _setup(machine, "08-jq-field")
    _solve(machine, "08-jq-field")
    old = _home_file(machine, "first-code.txt").strip()
    _setup(machine, "08-jq-field")  # a new start: new codes, and the file is cleared
    _try(machine, f"echo {old} > ~/first-code.txt")
    _assert_failing_with_hints(machine, "08-jq-field", "with the code of an earlier start")


@pytest.mark.docker
def test_08_equally_correct_alternatives_pass(machine):
    _alternative(
        machine, "08-jq-field",
        "curl -s -m 5 " + BASE + "/items | jq -r '.items[] | select(.id==1) | .code' > ~/first-code.txt",
        "select by id",
    )
    _alternative(
        machine, "08-jq-field",
        "curl -s -m 5 " + BASE + "/items | jq --raw-output '.items[0].code' | tr -d '\\n' > ~/first-code.txt",
        "--raw-output and no trailing newline",
    )
    _alternative(
        machine, "08-jq-field",
        "curl -s -m 5 " + BASE + "/items | jq '.items[0].code' | tr -d '\"' > ~/first-code.txt",
        "the quotes removed with tr",
    )
    _alternative(
        machine, "08-jq-field",
        "printf '  %s  \\n' \"$(" + FIRST_CODE + ")\" > ~/first-code.txt",
        "spaces around the value",
    )
