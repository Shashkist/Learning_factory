"""Acceptance tests for issue #693: lab content "Flask 1: routes and a small JSON API" (en + he), lesson 30 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/api/flask-1/lab.yaml   category dir `api` (next to `api-1`; the constant CATEGORY below
    is the only place that names it), lab id `flask-1`.
    module: 3, lesson: 30 (D191 v2 numbering: M3 is 25-33), image: term, sudo: false (explicit key),
    internet: false (offline: no `allow_domains`), status: published (D191), time_limit_min between 30
    and 60, 6 to 10 tasks.

What the student builds: a Flask app in ~/app/app.py (the image holds Flask 3, nothing is installed)
    The student edits the file, runs it with `python3 ~/app/app.py` (the file ends with an
    `if __name__ == "__main__": app.run(...)` block) and tries it with curl in a second terminal. The
    data lives in a Python list in memory. Every setup (re)writes ~/app/app.py as the starting state of
    its task (below), owned by `student` (made through `su student`, root has no CAP_CHOWN), starts NO
    server, and stops any server that the student left running on port 5000 (as `student`). It replaces
    app.py (and ~/app) whatever the student left there (a link, a directory, a FIFO) without ever writing
    or blocking through it; root has no CAP_DAC_OVERRIDE, so the removal runs as `student`.
    The API, as the checks see it (all JSON; the seed list is in the starter from task 01 on):
        GET  /health        200 {"status": "ok"} exactly, Content-Type application/json
        GET  /items         200 a JSON LIST (the top level is an array, not an object that wraps it) of
                            {"id": int, "name": str}; it starts with the seed items
                            {"id": 1, "name": "pen"} and {"id": 2, "name": "notebook"}
        POST /items         JSON body {"name": "..."} (Content-Type application/json): 201 and the created
                            item {"id", "name"}; the id is an integer that no other item has; the item is
                            stored (it shows in GET /items and in GET /items/<id>).
        GET  /items/<id>    200 the item, or 404 {"error": "<text>"} for an id no item has. Ids that are
                            not a number (`abc`) also answer 404.
        POST /items         with no usable name (body {}, {"title": "x"}, {"name": ""}, {"name": 123},
                            a JSON list) answers 400 {"error": "<text>"} and stores nothing; a body that
                            is not JSON at all (text/plain, or `{broken` as JSON) answers 400, 415 or 422
                            (never 200, 201 or 500) and stores nothing. `name` must be a non-empty string.
        port 5000           `python3 ~/app/app.py` listens on 127.0.0.1 port 5000 (host 0.0.0.0 is fine too).

Tasks (ids and order are fixed; kind in brackets; the check's items are fixed too)
    01-health       [hands-on]  Starter: the seed list and the `__main__` block, no routes. The student adds
                                GET /health. Items: (1) the app starts and answers on port 5000, (2) GET
                                /health answers 200, (3) the body is exactly {"status": "ok"} with a JSON
                                content type.
    02-list-items   [hands-on]  Starter: task 01 solved. The student adds GET /items. Items: (1) the app
                                starts and answers, (2) GET /items answers 200 with a JSON content type,
                                (3) the body is a JSON list of objects with id and name, (4) it holds the
                                seed items 1 (pen) and 2 (notebook) first.
    03-post-item    [hands-on]  Starter: tasks 01 and 02 solved. The student adds POST /items. Items: (1) the
                                app starts and answers, (2) a POST with a random name answers 201, (3) the
                                reply is the item (the name that was sent, an integer id), and two POSTs get
                                two different ids, (4) both items show in GET /items.
    04-quiz-404     [quiz]      what a missing item must answer: right option is `404 Not Found`; the options
                                include 200, 400 and 500 (no other option says 404).
    05-item-by-id   [hands-on]  THE TRAP (D191): the natural first version returns the error text with the
                                default status 200. Starter: tasks 01 to 03 solved. The student adds GET
                                /items/<id>. Items: (1) the app starts and answers, (2) an item that the check
                                created a moment ago (random name) and seed item 1 come back with 200 and
                                the same data, (3) hidden random ids that no item has (numbers from 1000
                                to 99999, two of them, and `abc`) answer 404, (4) for a missing number
                                the body is JSON with an "error" key. The failing hint of item 3 names 404
                                (and says that 200 with an error text is not the same). solution.en.md
                                explains 200 versus 404 and the word "status".
    06-bad-post     [hands-on]  Starter: tasks 01 to 03 and 05 solved, POST has no validation. The student
                                makes POST /items refuse a body without a usable name with 400 and a JSON
                                error, and store nothing. Items: (1) the app starts and answers, (2) the
                                five JSON bodies above answer exactly 400 with an "error" body, (3) a body
                                that is not JSON answers 400, 415 or 422, (4) none of the bad requests
                                stored anything (GET /items is unchanged) and a good POST still answers 201.
                                The task text says that `name` must be a non-empty string.
    07-port-5000    [hands-on]  Starter: the whole API works but ends with app.run(host="127.0.0.1",
                                port=5050). The student runs it on port 5000. Items: (1) the app started with
                                `python3 ~/app/app.py` listens on 127.0.0.1 port 5000, (2) on that port
                                /health, /items, POST, GET one and a missing id all behave as above.

How a check works (every hands-on check): it runs as root, never executes student code as root. It first
    stops every process of `student` that listens on port 5000 (as `student`, whatever its name: the student's
    own leftover app, or a look-alike server) so that a server left running can neither fail the check nor
    answer for the file, then starts `python3 /home/student/app/app.py` ITSELF
    as `student` (the check scripts keep the data of one start in memory, so the student's list is not
    touched), under `ulimit -v 98304` (D214) and `timeout` (SIGKILL after the limit, so an app that ignores
    SIGTERM is gone too), waits at most about 6 s for port 5000 and calls it with HIDDEN random requests (new
    random names and ids on every run, never the examples of the task text). It stops the app afterwards:
    nothing it started is left running and nothing listens on 5000 when it ends. check.sh protocol (spec
    section 7, asserted exactly): finishes in under 20 s even when the app hangs, never listens, floods its
    output or is a FIFO or a link, prints `PASS <n>` or `FAIL <n> <hint>` per checklist item, exactly one such
    line per item, exit 0 only when all pass, every FAIL line carries a non-empty hint of at most 300
    characters, printable only. Output of the student's app never reaches the check's output as protocol
    lines, and student text reaches a hint only through printf '%s'. The check never changes app.py.

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md, solution.he.md
    (the validator's files), setup.sh, check.sh and the exam-only `solution.sh` (the commands that solve the
    task, run as `student` through a login shell; they edit ~/app/app.py and leave no server running).
    All .sh files: LF endings, `#!/bin/sh` or `#!/bin/bash` (or `/usr/bin/env`) shebang, mode 0755 in git.
    The task texts show the exact names in code spans in both languages (see TEXT_PINS). The quiz lives in
    lab.yaml (`kind: quiz`, question, options, `correct` index), both languages.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags (the #12 exam's
`machine` fixture; no network at all). Students and names are fake. No real student data.
"""
# ruff: noqa: F811, E501
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
from test_issue_12_linux_1 import (  # noqa: F401  (fixtures are used by name)
    _as_root,
    _docker,
    _text,
    image,
    machine,
    runtime_flag,
)

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
CONTENT_ROOT = REPO_ROOT / "labs" / "content"
CATEGORY = "api"
LAB_DIR = CONTENT_ROOT / CATEGORY / "flask-1"
LAB_ID = "flask-1"
LAB_KEY = f"{CATEGORY}/flask-1"

TASKS = [
    ("01-health", "hands-on"),
    ("02-list-items", "hands-on"),
    ("03-post-item", "hands-on"),
    ("04-quiz-404", "quiz"),
    ("05-item-by-id", "hands-on"),
    ("06-bad-post", "hands-on"),
    ("07-port-5000", "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
# the number of checklist items that the docstring pins
N_ITEMS = {"01-health": 3, "02-list-items": 4, "03-post-item": 4, "05-item-by-id": 4, "06-bad-post": 4, "07-port-5000": 2}
# exact names and values that the en and he task texts show in code spans
TEXT_PINS = {
    "01-health": ["~/app/app.py", "/health", '{"status": "ok"}', "python3 ~/app/app.py"],
    "02-list-items": ["GET /items", "pen", "notebook"],
    "03-post-item": ["POST /items", "201", "name"],
    "05-item-by-id": ["GET /items/", "404", '"error"'],
    "06-bad-post": ["POST /items", "400", '"error"', "name"],
    "07-port-5000": ["5000", "python3 ~/app/app.py", "app.run"],
}
HEBREW = re.compile("[֐-׿]")
HOME = "/home/student"
PORT = 5000
BASE = f"http://127.0.0.1:{PORT}"
APP_FILE = f"{HOME}/app/app.py"
STUDENT_ULIMIT = 98304 * 1024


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


def test_lab_is_module_3_lesson_30_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (3, 30)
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


def test_checklists_have_the_pinned_number_of_items():
    for task_id, n in N_ITEMS.items():
        assert _n_items(task_id) == n, f"{task_id} must have {n} checklist items"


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


def test_404_quiz_right_answer_is_404_not_found_and_only_that_option_says_it():
    task = _task("04-quiz-404")
    q = task.question["en"]
    assert "missing" in q.lower() or "not exist" in q.lower() or "no item" in q.lower()
    right = task.options[task.correct]["en"]
    assert re.search(r"\b404\b", right) and re.search(r"not found", right, re.I)
    assert not re.search(r"\b404\b", " ".join(_others(task))), "a wrong option also says 404"
    for code in ("200", "400", "500"):
        assert any(re.search(rf"\b{code}\b", o) for o in _others(task)), (
            f"{code} is a plausible wrong option and must be there"
        )
    for opt in task.options:
        assert re.search(r"\b[2-5]0\d\b", opt["he"]), "he options keep the status code digits"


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


def test_the_trap_200_with_an_error_body_is_explained_in_the_solution():
    d = _task_dir("05-item-by-id")
    sol = _text(d / "solution.en.md")
    assert "200" in sol and "404" in sol, "solution 05 must explain 200 versus 404"
    assert re.search(r"\bstatus\b", sol, re.I), "solution 05 must talk about the status code"
    he = _text(d / "solution.he.md")
    assert "200" in he and "404" in he
    for name in ("task.en.md", "task.he.md"):
        assert "404" in _text(d / name), f"{name} of 05 must give the status 404 (exact values, D191)"


def test_the_bad_post_task_says_that_name_must_be_a_non_empty_string():
    text = _text(_task_dir("06-bad-post") / "task.en.md").lower()
    assert re.search(r"non-empty\s+string", text), "task 06 must say that name is a non-empty string"


def test_check_scripts_run_student_code_only_as_student_with_ulimit_and_timeout():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "ulimit -v 98304" in code, f"check.sh of {task_id} must cap memory with ulimit -v 98304 (D214)"
        assert re.search(r"\btimeout\b", code), f"check.sh of {task_id} must bound the app with timeout"
        assert re.search(r"\bsu\b|\bsetpriv\b|\brunuser\b", code), (
            f"check.sh of {task_id} must start the app as student, not as root"
        )


def test_check_scripts_look_at_state_not_at_the_shell_history():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "bash_history" not in code and not re.search(r"\bhistory\b", code), (
            f"check.sh of {task_id} reads the shell history"
        )


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_scripts_bound_every_network_call(task_id):
    code = _text(_task_dir(task_id) / "check.sh")
    if re.search(r"\b(curl|http\.client|urllib|socket)\b", code):
        assert re.search(r"(-m\s*\d|--max-time|\btimeout\b|settimeout|timeout=)", code), (
            f"check.sh of {task_id} calls the app without a time bound"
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


def test_no_real_student_data_or_secret_in_the_lab():
    assert LAB_DIR.is_dir(), f"{LAB_DIR} is missing"
    for path in LAB_DIR.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert not re.search(r"\b\d{9}\b", text), f"{path} holds a 9-digit number (an ID?)"
        assert not re.search(r"(?i)\b(sk-[a-z0-9]{10,}|AKIA[0-9A-Z]{12,}|ghp_[A-Za-z0-9]{20,})", text), (
            f"{path} holds a real looking secret"
        )
        for addr in re.findall(r"[\w.+-]+@([\w-]+\.[\w.-]+)", text):
            assert addr.lower() in {"example.com", "example.org", "example.net"}, (
                f"{path} holds an e-mail address at {addr}"
            )


# ---------------------------------------------------------------- the apps the exam writes into ~/app/app.py

HEAD = (
    "from flask import Flask, jsonify, request\n\n"
    "app = Flask(__name__)\n"
    'ITEMS = [{"id": 1, "name": "pen"}, {"id": 2, "name": "notebook"}]\n\n\n'
)
HEALTH = '@app.route("/health")\ndef health():\n    return jsonify({"status": "ok"})\n\n\n'
LIST = '@app.route("/items")\ndef list_items():\n    return jsonify(ITEMS)\n\n\n'
POST = (
    '@app.route("/items", methods=["POST"])\n'
    "def add_item():\n"
    "    data = request.get_json(silent=True)\n"
    '    if not isinstance(data, dict) or not isinstance(data.get("name"), str) or not data["name"].strip():\n'
    '        return jsonify({"error": "name is required"}), 400\n'
    '    item = {"id": max(i["id"] for i in ITEMS) + 1, "name": data["name"]}\n'
    "    ITEMS.append(item)\n"
    "    return jsonify(item), 201\n\n\n"
)
GET_ONE = (
    '@app.route("/items/<int:item_id>")\n'
    "def get_item(item_id):\n"
    "    for item in ITEMS:\n"
    '        if item["id"] == item_id:\n'
    "            return jsonify(item)\n"
    '    return jsonify({"error": "item not found"}), 404\n\n\n'
)
MAIN = 'if __name__ == "__main__":\n    app.run(host="127.0.0.1", port=5000)\n'


def make_app(head=HEAD, health=HEALTH, list_=LIST, post=POST, get_one=GET_ONE, main=MAIN) -> str:
    return head + health + list_ + post + get_one + main


REF = make_app()


def _sub(old: str, new: str, src: str = REF) -> str:
    assert old in src, f"exam bug: {old!r} is not in the app it changes"
    return src.replace(old, new)


# the trap and its neighbours (get_one)
GET_ONE_TRAP = GET_ONE.replace('return jsonify({"error": "item not found"}), 404', 'return jsonify({"error": "item not found"})')
GET_ONE_ABORT = GET_ONE.replace('    return jsonify({"error": "item not found"}), 404', "    from flask import abort\n\n    abort(404)")
GET_ONE_HARD = GET_ONE.replace(
    '    return jsonify({"error": "item not found"}), 404',
    '    if item_id == 999:\n        return jsonify({"error": "item not found"}), 404\n    return jsonify({"error": "item not found"})',
)
GET_ONE_ALWAYS_404 = '@app.route("/items/<int:item_id>")\ndef get_item(item_id):\n    return jsonify({"error": "item not found"}), 404\n\n\n'
GET_ONE_INDEX = '@app.route("/items/<int:item_id>")\ndef get_item(item_id):\n    return jsonify(ITEMS[item_id - 1])\n\n\n'
GET_ONE_STR = (
    '@app.route("/items/<item_id>")\n'
    "def get_item(item_id):\n"
    "    for item in ITEMS:\n"
    '        if item["id"] == int(item_id):\n'
    "            return jsonify(item)\n"
    '    return jsonify({"error": "item not found"}), 404\n\n\n'
)
GET_ONE_STR_OK = (
    '@app.route("/items/<item_id>")\n'
    "def get_item(item_id):\n"
    "    try:\n"
    "        wanted = int(item_id)\n"
    "    except ValueError:\n"
    '        return jsonify({"error": "item not found"}), 404\n'
    "    found = next((i for i in ITEMS if i[\"id\"] == wanted), None)\n"
    "    if found is None:\n"
    '        return jsonify({"error": "item " + item_id + " not found"}), 404\n'
    "    return jsonify(found)\n\n\n"
)
GET_ONE_HANDLER = (
    "from flask import abort\n\n\n"
    '@app.errorhandler(404)\n'
    "def not_found(err):\n"
    '    return jsonify({"error": "not found"}), 404\n\n\n'
    '@app.get("/items/<int:item_id>")\n'
    "def get_item(item_id):\n"
    '    found = [i for i in ITEMS if i["id"] == item_id]\n'
    "    if not found:\n"
    "        abort(404)\n"
    "    return jsonify(found[0])\n\n\n"
)
GET_ONE_SEED_ONLY = (
    "SEED = list(ITEMS)\n\n\n"
    '@app.route("/items/<int:item_id>")\n'
    "def get_item(item_id):\n"
    "    for item in SEED:\n"
    '        if item["id"] == item_id:\n'
    "            return jsonify(item)\n"
    '    return jsonify({"error": "item not found"}), 404\n\n\n'
)

# POST variants
BAD = '        return jsonify({"error": "name is required"}), 400\n'
POST_NO_VALIDATION = (
    '@app.route("/items", methods=["POST"])\n'
    "def add_item():\n"
    "    data = request.get_json(silent=True) or {}\n"
    '    item = {"id": max(i["id"] for i in ITEMS) + 1, "name": data.get("name")}\n'
    "    ITEMS.append(item)\n"
    "    return jsonify(item), 201\n\n\n"
)
POST_ERROR_200 = POST.replace(BAD, '        return jsonify({"error": "name is required"})\n')
POST_APPENDS_THEN_400 = POST.replace(
    BAD,
    '        ITEMS.append({"id": max(i["id"] for i in ITEMS) + 1, "name": None})\n' + BAD,
)
POST_ALLOWS_EMPTY = (
    '@app.route("/items", methods=["POST"])\n'
    "def add_item():\n"
    "    data = request.get_json(silent=True)\n"
    '    if not isinstance(data, dict) or not isinstance(data.get("name"), str):\n'
    + BAD
    + '    item = {"id": max(i["id"] for i in ITEMS) + 1, "name": data["name"]}\n'
    "    ITEMS.append(item)\n"
    "    return jsonify(item), 201\n\n\n"
)
POST_TRUTHY_ONLY = (
    '@app.route("/items", methods=["POST"])\n'
    "def add_item():\n"
    "    data = request.get_json(silent=True)\n"
    '    if not data or not data.get("name"):\n'
    + BAD
    + '    item = {"id": max(i["id"] for i in ITEMS) + 1, "name": data["name"]}\n'
    "    ITEMS.append(item)\n"
    "    return jsonify(item), 201\n\n\n"
)
POST_LOADS = (
    '@app.route("/items", methods=["POST"])\n'
    "def add_item():\n"
    "    import json\n\n"
    "    data = json.loads(request.data)\n"
    '    if not isinstance(data, dict) or not isinstance(data.get("name"), str) or not data["name"].strip():\n'
    + BAD
    + '    item = {"id": max(i["id"] for i in ITEMS) + 1, "name": data["name"]}\n'
    "    ITEMS.append(item)\n"
    "    return jsonify(item), 201\n\n\n"
)
POST_ABORT_HTML = (
    '@app.route("/items", methods=["POST"])\n'
    "def add_item():\n"
    "    from flask import abort\n\n"
    "    data = request.get_json(silent=True)\n"
    '    if not isinstance(data, dict) or not isinstance(data.get("name"), str) or not data["name"].strip():\n'
    "        abort(400)\n"
    '    item = {"id": max(i["id"] for i in ITEMS) + 1, "name": data["name"]}\n'
    "    ITEMS.append(item)\n"
    "    return jsonify(item), 201\n\n\n"
)
POST_FORCE = POST.replace("request.get_json(silent=True)", "request.get_json(force=True, silent=True)")
POST_HANDLER = (
    "from flask import abort\n\n\n"
    '@app.errorhandler(400)\n'
    "def bad_request(err):\n"
    '    return jsonify({"error": "bad request"}), 400\n\n\n'
    '@app.post("/items")\n'
    "def add_item():\n"
    "    data = request.get_json(silent=True) or {}\n"
    '    name = data.get("name") if isinstance(data, dict) else None\n'
    "    if not isinstance(name, str) or name.strip() == \"\":\n"
    "        abort(400)\n"
    '    item = {"id": len(ITEMS) + 1, "name": name}\n'
    "    ITEMS.append(item)\n"
    "    return jsonify(item), 201\n\n\n"
)
# task 03 variants
POST_200 = POST.replace("return jsonify(item), 201", "return jsonify(item)")
POST_HARD = (
    '@app.route("/items", methods=["POST"])\n'
    "def add_item():\n"
    '    return jsonify({"id": 3, "name": "tea-mug"}), 201\n\n\n'
)
POST_NOT_STORED = POST.replace("    ITEMS.append(item)\n", "")
POST_CONST_ID = POST.replace('max(i["id"] for i in ITEMS) + 1', "3")
POST_NAME_IGNORED = POST.replace('"name": data["name"]', '"name": "item"')
POST_LIST_REPLY = POST.replace("return jsonify(item), 201", "return jsonify(ITEMS), 201")
POST_COUNTER = (
    "NEXT_ID = [3]\n\n\n"
    '@app.route("/items", methods=["POST"])\n'
    "def add_item():\n"
    "    global NEXT_ID\n"
    "    data = request.get_json(silent=True)\n"
    '    item = {"id": NEXT_ID[0], "name": data["name"]}\n'
    "    NEXT_ID[0] += 1\n"
    "    ITEMS.append(item)\n"
    "    return item, 201\n\n\n"
)
POST_RESPONSE = (
    "from flask import make_response\n\n\n"
    '@app.route("/items", methods=["POST"])\n'
    "def add_item():\n"
    "    data = request.get_json()\n"
    '    item = {"id": len(ITEMS) + 1, "name": data["name"]}\n'
    "    ITEMS.append(item)\n"
    "    return make_response(jsonify(item), 201)\n\n\n"
)
# the same apps for the other routes
LOG_SNIPPET = (
    "import json as _json\n\n\n"
    "@app.after_request\n"
    "def _log(resp):\n"
    '    with open("/tmp/seen-693.log", "a") as fh:\n'
    "        fh.write(_json.dumps([request.method, request.full_path, request.get_data(as_text=True), resp.status_code]) + \"\\n\")\n"
    "    return resp\n\n\n"
)
LOG_APP = make_app(head=HEAD + LOG_SNIPPET)
CTX_APP = (
    "import json as _j\nimport os as _o\nimport resource as _r\n\n"
    '_f = open("/tmp/ctx-693.json", "w")\n'
    "_f.write(_j.dumps([_o.getuid(), _r.getrlimit(_r.RLIMIT_AS)[0]]))\n"
    "_f.close()\n" + REF
)
HANG_APP = REF.replace(
    "app = Flask(__name__)\n",
    "app = Flask(__name__)\n\n\n@app.before_request\ndef _slow():\n    import time\n\n    time.sleep(3600)\n\n\n",
    1,
)
SLOW_START_APP = REF.replace(
    'if __name__ == "__main__":\n', 'if __name__ == "__main__":\n    import time\n\n    time.sleep(3)\n'
)
SERVER_5050 = REF.replace("port=5000", "port=5050")
STARTER_NO_ROUTES = make_app(health="", list_="", post="", get_one="")


def _put_app(machine: str, src: str):
    """Write ~/app/app.py as the student (a plain file, whatever was there before)."""
    r = _student(
        machine,
        "set -e\nmkdir -p ~/app\nrm -rf ~/app/app.py\n"
        f"cat > ~/app/app.py <<'EOS_693'\n{src}\nEOS_693\n",
    )
    assert r.returncode == 0, f"could not write app.py: {r.stderr}"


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

# Runs as `student` (root in a lab container has no CAP_KILL, D200). Counts or kills the student's
# processes whose command line has an argument named app.py.
_APP_PROCS = r"""
import os, signal, sys, time
me = os.getpid()
mode = sys.argv[1]


def procs():
    found = []
    for pid in [d for d in os.listdir("/proc") if d.isdigit()]:
        try:
            args = open(f"/proc/{pid}/cmdline").read().split("\0")
            state = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[0]
        except OSError:
            continue
        if int(pid) != me and "python" in args[0] and any(os.path.basename(a) == "app.py" for a in args[1:]) and state != "Z":
            found.append(int(pid))
    return found


if mode == "count":
    print(len(procs()))
else:
    deadline = time.time() + 8
    while procs() and time.time() < deadline:
        for pid in procs():
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        time.sleep(0.2)
"""


@pytest.fixture(scope="module")
def docker_available():
    """A missing Docker fails (it never skips): the docker cases run in CI."""
    assert shutil.which("docker") is not None, "docker is not installed"
    assert _docker("info", check=False, timeout=60).returncode == 0, "the Docker daemon is not reachable"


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
    """Exactly one PASS/FAIL line per checklist item, whatever the student's app printed."""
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
    return res, parsed


def _hints(parsed) -> str:
    return " | ".join(it.hint for it in parsed.items.values() if not it.passed)


def _listeners(machine: str, port: int = PORT) -> list[tuple[str, int]]:
    """(hex address, uid) of the listening sockets on a TCP port, read from /proc/net."""
    res = _docker("exec", "-i", machine, "python3", "-", str(port), check=False, timeout=60, stdin=_LISTENERS)
    return [(a, int(u)) for a, u in (line.split() for line in res.stdout.splitlines())]


def _app_procs(machine: str, mode: str = "count") -> int:
    res = _docker(
        "exec", "-u", "student", "-i", machine, "python3", "-", mode,
        check=False, timeout=60, stdin=_APP_PROCS,
    )
    return int(res.stdout.strip() or "0") if mode == "count" else 0


def _assert_clean(machine: str, where: str):
    """Nothing the check started is left: no server on 5000, no app.py process of the student."""
    assert not _listeners(machine), f"something still listens on port {PORT} {where}"
    assert _app_procs(machine) == 0, f"a python app.py process of the student is left {where}"


def _exists(machine: str, path: str) -> bool:
    return _root(machine, f"test -e {path} -o -L {path}").returncode == 0


def _near_miss(machine, task_id, src, why):
    """Fresh state of the task, then a plausible wrong app.py: the check must refuse it."""
    _setup(machine, task_id)
    _put_app(machine, src)
    return _assert_failing_with_hints(machine, task_id, f"for {why}")


def _alternative(machine, task_id, src, why):
    _setup(machine, task_id)
    _put_app(machine, src)
    return _assert_passing(machine, task_id, why)


START_APP = (
    "cd ~/app && setsid nohup python3 app.py >/tmp/app-693.out 2>&1 </dev/null &\n"
    f"for i in $(seq 1 60); do curl -s -m 1 -o /dev/null {BASE}/health && break; sleep 0.25; done\n"
)


# ---------------------------------------------------------------- docker: setup shapes


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_writes_the_starter_app_owned_by_student_and_starts_no_server(machine, task_id):
    _setup(machine, task_id)
    assert _exists(machine, APP_FILE), f"setup of {task_id} must write ~/app/app.py"
    for path in (f"{HOME}/app", APP_FILE):
        owner = _root(machine, f"stat -c %U {path}").stdout.strip()
        assert owner == "student", f"{path} must belong to student, not {owner}"
    assert _root(machine, f"test -f {APP_FILE} -a ! -L {APP_FILE}").returncode == 0, "app.py is a plain file"
    src = _root(machine, f"cat {APP_FILE}").stdout
    assert re.search(r"from flask import|import flask", src), "the starter is a Flask app"
    assert '"__main__"' in src or "'__main__'" in src, "the starter ends with the __main__ block"
    assert "pen" in src and "notebook" in src, "the starter holds the seed items"
    r = _student(machine, f"python3 -m py_compile {APP_FILE} && echo compiled")
    assert "compiled" in r.stdout, f"the starter app of {task_id} does not compile: {r.stderr}"
    _assert_clean(machine, f"after setup of {task_id}")


@pytest.mark.docker
def test_the_starter_of_task_01_has_no_routes_and_the_starter_of_07_runs_on_5050(machine):
    _setup(machine, "01-health")
    res, parsed = _assert_failing_with_hints(machine, "01-health", "on the starter of task 01")
    assert parsed.items[1].passed, "the starter app starts and answers (item 1 passes)"
    assert not parsed.items[2].passed and not parsed.items[3].passed
    _setup(machine, "07-port-5000")
    src = _root(machine, f"cat {APP_FILE}").stdout
    assert "5050" in src and "5000" not in src, "the starter of task 07 runs on port 5050"
    res, parsed = _assert_failing_with_hints(machine, "07-port-5000", "on the starter of task 07")
    assert not parsed.items[1].passed and "5000" in parsed.items[1].hint


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["02-list-items", "03-post-item", "05-item-by-id", "06-bad-post"])
def test_setup_builds_on_the_earlier_tasks_so_their_checks_pass(machine, task_id):
    """Setup alone is the start of the task: everything the earlier tasks asked for is already in app.py."""
    _setup(machine, task_id)
    earlier = [t for t in HANDS_ON_IDS[: HANDS_ON_IDS.index(task_id)] if t != "07-port-5000"]
    assert earlier
    for e in earlier:
        _assert_passing(machine, e, f"the check of {e} on the starter of {task_id}")


@pytest.mark.docker
def test_setup_stops_a_server_that_the_student_left_on_port_5000(machine):
    _setup(machine, "05-item-by-id")
    _put_app(machine, REF)
    _try(machine, START_APP)
    assert _listeners(machine), "the exam's server did not start"
    _setup(machine, "05-item-by-id")
    assert not _listeners(machine), "setup must stop the student's leftover server"
    assert _app_procs(machine) == 0


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["01-health", "05-item-by-id"])
def test_setup_never_writes_through_a_link_that_the_student_made(machine, task_id):
    _root(machine, "echo untouched > /tmp/victim-693; chmod 644 /tmp/victim-693; mkdir -p /tmp/vdir-693; chmod 755 /tmp/vdir-693")
    _setup(machine, task_id)
    _try(machine, "rm -rf ~/app/app.py; ln -s /tmp/victim-693 ~/app/app.py")
    _setup(machine, task_id)
    assert _root(machine, "cat /tmp/victim-693").stdout.strip() == "untouched", "setup wrote through a link"
    assert _root(machine, f"test -f {APP_FILE} -a ! -L {APP_FILE}").returncode == 0
    _try(machine, "rm -rf ~/app; ln -s /tmp/vdir-693 ~/app")
    _setup(machine, task_id)
    assert not _exists(machine, "/tmp/vdir-693/app.py"), "setup wrote into a folder behind a link"
    assert _root(machine, f"test -f {APP_FILE} -a ! -L {APP_FILE} -a ! -L {HOME}/app").returncode == 0
    _assert_clean(machine, "after setup")


# ---------------------------------------------------------------- docker: every task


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
    _assert_protocol_lines(res, task_id, "on an untouched machine (no ~/app at all)")
    for it in parsed.items.values():
        assert it.passed or (it.hint and len(it.hint) <= 300)


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_is_idempotent(machine, task_id):
    _setup(machine, task_id)
    first = _root(machine, f"cat {APP_FILE}").stdout
    _setup(machine, task_id)
    assert _root(machine, f"cat {APP_FILE}").stdout == first
    _assert_failing_with_hints(machine, task_id, "after setup ran twice")
    _assert_clean(machine, "after setup ran twice")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_alone_builds_the_starting_state_and_solution_passes_every_item(machine, task_id):
    _setup(machine, task_id)  # fresh container: only this task's setup (self-contained)
    _solve(machine, task_id)
    _assert_clean(machine, "after solution.sh (it leaves no server running)")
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
def test_a_complete_api_written_by_the_exam_passes_every_check(machine, task_id):
    """The reference app (all routes, validation, port 5000) satisfies every task's check."""
    _setup(machine, task_id)
    _put_app(machine, REF)
    _assert_passing(machine, task_id, "the complete reference API")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["01-health", "05-item-by-id", "07-port-5000"])
def test_the_check_ignores_the_commands_in_the_shell_history(machine, task_id):
    _setup(machine, task_id)
    solution = _text(_task_dir(task_id) / "solution.sh")
    r = _student(
        machine,
        "cat > ~/.bash_history <<'EOS_693'\n" + solution + "\nEOS_693\n"
        "echo 'curl -i http://127.0.0.1:5000/health; sed -i s/5050/5000/ ~/app/app.py' >> ~/.bash_history\n",
    )
    assert r.returncode == 0, r.stderr
    _assert_failing_with_hints(machine, task_id, "with the commands only in the shell history")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_the_check_changes_nothing_in_app_py_and_leaves_nothing_running(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    before = _root(machine, f"sha256sum {APP_FILE}; ls -la {HOME}/app").stdout
    _check(machine, task_id)
    _check(machine, task_id)
    assert _root(machine, f"sha256sum {APP_FILE}; ls -la {HOME}/app").stdout == before
    _assert_clean(machine, "after the check")


@pytest.mark.docker
def test_the_check_starts_the_app_itself_as_student_under_ulimit_v_98304(machine):
    _setup(machine, "01-health")
    _put_app(machine, CTX_APP)
    _student(machine, "rm -f /tmp/ctx-693.json")
    _assert_passing(machine, "01-health", "an app that records how it was started")
    uid, limit = json.loads(_root(machine, "cat /tmp/ctx-693.json").stdout)
    assert uid == int(_root(machine, "id -u student").stdout.strip()), "the app must run as student, never as root"
    assert limit == STUDENT_ULIMIT, f"the app must run under ulimit -v 98304 (D214), got {limit}"
    assert _root(machine, "stat -c %U /tmp/ctx-693.json").stdout.strip() == "student"


def _seen(machine: str) -> list[list]:
    # root has no CAP_DAC_OVERRIDE in a lab container: the student owns the log, so the student clears it
    out = _student(machine, "cat /tmp/seen-693.log; : > /tmp/seen-693.log").stdout
    return [json.loads(line) for line in out.splitlines() if line.strip()]


@pytest.mark.docker
def test_03_the_check_posts_new_random_names_on_every_run(machine):
    _setup(machine, "03-post-item")
    _put_app(machine, LOG_APP)
    _student(machine, "rm -f /tmp/seen-693.log")
    runs = []
    for _ in range(2):
        _assert_passing(machine, "03-post-item", "the reference app with a request log")
        posts = [r for r in _seen(machine) if r[0] == "POST" and r[3] == 201]
        names = {json.loads(r[2])["name"] for r in posts}
        assert len(posts) >= 2 and len(names) >= 2, f"the check must POST at least two different names: {posts}"
        runs.append(names)
    assert not (runs[0] & runs[1]), f"the hidden names must be new on every run: {runs}"
    task_text = _text(_task_dir("03-post-item") / "task.en.md") + _text(_task_dir("03-post-item") / "task.he.md")
    for name in runs[0] | runs[1]:
        assert name not in task_text, f"the hidden name {name!r} is an example from the task text"


@pytest.mark.docker
def test_05_the_check_asks_for_new_random_missing_ids_on_every_run(machine):
    _setup(machine, "05-item-by-id")
    _put_app(machine, LOG_APP)
    _student(machine, "rm -f /tmp/seen-693.log")
    runs = []
    for _ in range(2):
        _assert_passing(machine, "05-item-by-id", "the reference app with a request log")
        seen = _seen(machine)
        missing = set()
        for method, path, _body, status in seen:
            m = re.match(r"/items/(\d+)\?$|/items/(\d+)$", path)
            if method == "GET" and m and status == 404:
                missing.add(int(m.group(1) or m.group(2)))
        assert len(missing) >= 2, f"the check must ask for at least two missing numbers: {seen}"
        assert all(1000 <= n <= 99999 for n in missing), f"missing ids are 1000..99999: {missing}"
        assert any(p.startswith("/items/abc") for _m, p, _b, _s in seen), "the check also asks for /items/abc"
        assert any(m == "POST" and s == 201 for m, _p, _b, s in seen), "the check creates an item to read it back"
        runs.append(missing)
    assert runs[0] != runs[1], f"the hidden missing ids must be new on every run: {runs}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["01-health", "03-post-item", "05-item-by-id"])
def test_a_server_whose_every_request_hangs_ends_the_check_in_time_with_hints(machine, task_id):
    _setup(machine, task_id)
    _put_app(machine, HANG_APP)
    res, _ = _assert_failing_with_hints(machine, task_id, "with an app whose requests never answer")
    assert len(res.stdout) < 5000
    _assert_clean(machine, "after a check of an app that hangs")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["02-list-items", "06-bad-post"])
def test_an_app_that_needs_three_seconds_to_start_still_passes(machine, task_id):
    _alternative(machine, task_id, SLOW_START_APP, "an app that waits 3 s before it listens")
    _assert_clean(machine, "after the check")


# apps that never listen, or that attack the check: always a FAIL with hints, in time, nothing left over
NEVER_LISTENS = {
    "an endless loop": "while True:\n    pass\n",
    "a sleep that never ends": "import time\n\ntime.sleep(3600)\n",
    "an app that ignores SIGTERM and loops": "import signal\nimport time\n\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\nwhile True:\n    time.sleep(1)\n",
    "an app that allocates 500 MB": "x = bytearray(500_000_000)\nprint(len(x))\n",
    "an app that floods its output": "import sys\n\nwhile True:\n    sys.stdout.write('x' * 100000)\n    sys.stderr.write('y' * 100000)\n",
    "an import error": "import no_such_module_693\n",
    "an app that exits at once": "raise SystemExit(0)\n",
}


LISTEN_SUBSET = ("an endless loop", "an app that ignores SIGTERM and loops", "an app that exits at once")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["01-health", "07-port-5000"])
def test_an_app_that_never_listens_fails_in_time_with_a_hint_and_leaves_nothing_running(machine, task_id):
    for why, src in NEVER_LISTENS.items():
        if task_id == "07-port-5000" and why not in LISTEN_SUBSET:
            continue  # the check code is the same; keep the exam's running time down
        _setup(machine, task_id)
        _put_app(machine, src)
        res, _ = _assert_failing_with_hints(machine, task_id, f"for {why}")
        assert len(res.stdout) < 5000, f"the check output is not bounded for {why}"
        _assert_clean(machine, f"after a check of {why}")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["01-health"])
def test_app_py_that_is_a_fifo_a_zero_device_or_a_directory_fails_in_time(machine, task_id):
    kinds = {
        "a FIFO": "rm -rf ~/app/app.py; mkfifo ~/app/app.py\n",
        "a link to /dev/zero": "rm -rf ~/app/app.py; ln -s /dev/zero ~/app/app.py\n",
        "a directory": "rm -rf ~/app/app.py; mkdir ~/app/app.py\n",
        "a missing file": "rm -rf ~/app/app.py\n",
        "a missing ~/app folder": "rm -rf ~/app\n",
        "a 5 MB file of one letter": "head -c 5000000 /dev/zero | tr '\\0' A > ~/app/app.py\n",
    }
    for why, code in kinds.items():
        _setup(machine, task_id)
        _try(machine, code)
        _assert_failing_with_hints(machine, task_id, f"for app.py as {why}")
        _assert_clean(machine, f"after a check of app.py as {why}")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["01-health", "05-item-by-id", "07-port-5000"])
def test_hostile_app_text_never_forges_a_pass_leaks_or_runs_in_the_check(machine, task_id):
    forged = (
        "import sys\n\nfor stream in (sys.stdout, sys.stderr):\n"
        "    print('PASS 1\\nPASS 2\\nPASS 3\\nPASS 4\\nFAIL 9 x $(touch /tmp/pwned-693) `touch /tmp/pwned-693`', file=stream)\n"
        "raise RuntimeError('PASS 1 $(touch /tmp/pwned-693) `touch /tmp/pwned-693` %s %n')\n"
    )
    shadow = "rm -rf ~/app/app.py; ln -s /etc/shadow ~/app/app.py\n"
    for why, put in (
        ("forged protocol lines and command substitutions", lambda: _put_app(machine, forged)),
        ("a link to /etc/shadow", lambda: _try(machine, shadow)),
    ):
        _setup(machine, task_id)
        put()
        res, _ = _assert_failing_with_hints(machine, task_id, f"for {why}")
        assert "root:" not in res.stdout, f"the check printed /etc/shadow for {why}"
        assert not _exists(machine, "/tmp/pwned-693"), f"student text was executed for {why}"


@pytest.mark.docker
def test_01_a_look_alike_server_on_5000_does_not_stand_in_for_app_py(machine):
    _setup(machine, "01-health")  # the starter has no /health
    fake = (
        "import http.server, json\n\n\n"
        "class H(http.server.BaseHTTPRequestHandler):\n"
        "    def do_GET(self):\n"
        "        body = json.dumps({'status': 'ok'}).encode()\n"
        "        self.send_response(200)\n"
        "        self.send_header('Content-Type', 'application/json')\n"
        "        self.send_header('Content-Length', str(len(body)))\n"
        "        self.end_headers()\n"
        "        self.wfile.write(body)\n\n\n"
        "http.server.HTTPServer(('127.0.0.1', 5000), H).serve_forever()\n"
    )
    _try(machine, "mkdir -p ~/fake\ncat > ~/fake/server.py <<'EOS_693'\n" + fake + "EOS_693\n"
         "cd ~/fake && setsid nohup python3 server.py >/dev/null 2>&1 </dev/null &\n"
         f"for i in $(seq 1 40); do curl -s -m 1 -o /dev/null {BASE}/health && break; sleep 0.25; done\n")
    assert _listeners(machine), "the look-alike server did not start"
    _assert_failing_with_hints(machine, "01-health", "with a look-alike server on 5000 and an app.py without /health")


@pytest.mark.docker
def test_the_file_decides_not_the_server_the_student_left_running(machine):
    # an old server (starter code, no /health) is still running, but app.py is now right: PASS
    _setup(machine, "01-health")
    _try(machine, START_APP)
    assert _listeners(machine)
    _put_app(machine, REF)
    _assert_passing(machine, "01-health", "a fixed app.py while the old server still runs on 5000")
    _assert_clean(machine, "after the check (it also stops the student's leftover server)")
    # a good server is running, but app.py went back to the starter: FAIL
    _put_app(machine, REF)
    _try(machine, START_APP)
    _put_app(machine, STARTER_NO_ROUTES)
    _assert_failing_with_hints(machine, "01-health", "with a running server of code that app.py no longer has")


# ---------------------------------------------------------------- docker: 01 /health


@pytest.mark.docker
def test_01_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("no /health route", make_app(health="")),
        ("status OK in capitals", _sub('{"status": "ok"}', '{"status": "OK"}')),
        ("the plain text ok", _sub('return jsonify({"status": "ok"})', 'return "ok"')),
        ("an extra key in the body", _sub('{"status": "ok"}', '{"status": "ok", "up": True}')),
        ("JSON text with a text/html content type", _sub('return jsonify({"status": "ok"})', 'return __import__("json").dumps({"status": "ok"})')),
        ("the route /healthz", _sub('"/health"', '"/healthz"')),
        ("a wrong status code 201", _sub('return jsonify({"status": "ok"})', 'return jsonify({"status": "ok"}), 201')),
    ]
    for why, src in attempts:
        _near_miss(machine, "01-health", src, why)


@pytest.mark.docker
def test_01_equally_correct_alternatives_pass(machine):
    _alternative(machine, "01-health", _sub('return jsonify({"status": "ok"})', 'return {"status": "ok"}'), "a dict returned directly")
    _alternative(machine, "01-health", _sub('@app.route("/health")', '@app.get("/health")'), "@app.get")
    _alternative(machine, "01-health", _sub('jsonify({"status": "ok"})', 'jsonify(status="ok")'), "jsonify with a keyword")
    _alternative(machine, "01-health", _sub('host="127.0.0.1", port=5000', 'host="0.0.0.0", port=5000'), "host 0.0.0.0")


# ---------------------------------------------------------------- docker: 02 GET /items


@pytest.mark.docker
def test_02_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("no /items route", make_app(list_="")),
        ("the list wrapped in an object", _sub("return jsonify(ITEMS)", 'return jsonify({"items": ITEMS})')),
        ("JSON text with a text/html content type", _sub("return jsonify(ITEMS)", 'return __import__("json").dumps(ITEMS)')),
        ("an empty list", _sub("return jsonify(ITEMS)", "return jsonify([])")),
        ("a list of names only", _sub("return jsonify(ITEMS)", 'return jsonify([i["name"] for i in ITEMS])')),
        ("a list with other seed items", _sub("return jsonify(ITEMS)", 'return jsonify([{"id": 7, "name": "cup"}])')),
    ]
    for why, src in attempts:
        _, parsed = _near_miss(machine, "02-list-items", src, why)
        if why.startswith("the list wrapped"):
            assert not parsed.items[3].passed, "a wrapped list fails item 3 (a JSON list)"


@pytest.mark.docker
def test_02_equally_correct_alternatives_pass(machine):
    _alternative(machine, "02-list-items", _sub("return jsonify(ITEMS)", "return ITEMS"), "the list returned directly")
    _alternative(machine, "02-list-items", _sub("return jsonify(ITEMS)", "return jsonify(list(ITEMS))"), "a copy of the list")
    _alternative(machine, "02-list-items", _sub('"/items")', '"/items", methods=["GET"])', ), "an explicit GET")


# ---------------------------------------------------------------- docker: 03 POST /items


@pytest.mark.docker
def test_03_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("no POST route", make_app(post="")),
        ("the status 200 instead of 201", make_app(post=POST_200)),
        ("a hard-coded reply (the visible example)", make_app(post=POST_HARD)),
        ("an item that is not stored", make_app(post=POST_NOT_STORED)),
        ("the same id for every item", make_app(post=POST_CONST_ID)),
        ("the sent name ignored", make_app(post=POST_NAME_IGNORED)),
        ("the whole list as the reply", make_app(post=POST_LIST_REPLY)),
    ]
    for why, src in attempts:
        _, parsed = _near_miss(machine, "03-post-item", src, why)
        if why.startswith("the status 200"):
            assert "201" in _hints(parsed), "the hint for a 200 answer must name 201"


@pytest.mark.docker
def test_03_equally_correct_alternatives_pass(machine):
    _alternative(machine, "03-post-item", make_app(post=POST_COUNTER), "a counter for the ids, a tuple reply")
    _alternative(machine, "03-post-item", make_app(post=POST_RESPONSE), "make_response and len + 1 ids")
    _alternative(machine, "03-post-item", make_app(post=POST_HANDLER), "@app.post and errorhandler")


# ---------------------------------------------------------------- docker: 05 GET /items/<id> and the trap


@pytest.mark.docker
def test_05_the_trap_200_with_an_error_body_fails_and_the_hint_says_404(machine):
    _, parsed = _near_miss(machine, "05-item-by-id", make_app(get_one=GET_ONE_TRAP), "200 with an error body")
    assert not parsed.items[3].passed, "item 3 (missing ids answer 404) must be the failing one"
    assert parsed.items[2].passed, "the found items are right in this app"
    assert "404" in parsed.items[3].hint, f"the hint must name 404: {parsed.items[3].hint}"


@pytest.mark.docker
def test_05_other_wrong_apps_fail_with_a_hint(machine):
    attempts = [
        ("no route for one item", make_app(get_one="")),
        ("404 only for the id of the example", make_app(get_one=GET_ONE_HARD)),
        ("404 for every id, even an item that exists", make_app(get_one=GET_ONE_ALWAYS_404)),
        ("an IndexError (500) for a missing id", make_app(get_one=GET_ONE_INDEX)),
        ("an int() ValueError (500) for abc", make_app(get_one=GET_ONE_STR)),
        ("items created later are not found", make_app(get_one=GET_ONE_SEED_ONLY)),
    ]
    for why, src in attempts:
        _near_miss(machine, "05-item-by-id", src, why)


@pytest.mark.docker
def test_05_a_404_without_a_json_error_body_fails_item_4_only(machine):
    _, parsed = _near_miss(machine, "05-item-by-id", make_app(get_one=GET_ONE_ABORT), "abort(404) with an HTML body")
    assert parsed.items[3].passed and not parsed.items[4].passed
    assert "error" in parsed.items[4].hint.lower()


@pytest.mark.docker
def test_05_equally_correct_alternatives_pass(machine):
    _alternative(machine, "05-item-by-id", make_app(get_one=GET_ONE_STR_OK), "a string route with try/except")
    _alternative(machine, "05-item-by-id", make_app(get_one=GET_ONE_HANDLER), "abort(404) with a JSON errorhandler")


# ---------------------------------------------------------------- docker: 06 bad POST


@pytest.mark.docker
def test_06_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("no validation at all", make_app(post=POST_NO_VALIDATION)),
        ("200 with an error body", make_app(post=POST_ERROR_200)),
        ("a 400 that still stores an item", make_app(post=POST_APPENDS_THEN_400)),
        ("an empty name accepted", make_app(post=POST_ALLOWS_EMPTY)),
        ("a number as the name accepted", make_app(post=POST_TRUTHY_ONLY)),
        ("a crash (500) on text that is not JSON", make_app(post=POST_LOADS)),
        ("a 400 with an HTML body", make_app(post=POST_ABORT_HTML)),
    ]
    for why, src in attempts:
        _, parsed = _near_miss(machine, "06-bad-post", src, why)
        if why.startswith("200 with an error"):
            assert "400" in _hints(parsed), "the hint must name 400"


@pytest.mark.docker
def test_06_equally_correct_alternatives_pass(machine):
    _alternative(machine, "06-bad-post", make_app(post=POST_FORCE), "get_json(force=True, silent=True)")
    _alternative(machine, "06-bad-post", make_app(post=POST_HANDLER), "abort(400) with a JSON errorhandler")


# ---------------------------------------------------------------- docker: 07 port 5000


@pytest.mark.docker
def test_07_near_misses_fail_with_a_hint(machine):
    for why, src in (
        ("port 5050", SERVER_5050),
        ("port 5001", REF.replace("port=5000", "port=5001")),
    ):
        _, parsed = _near_miss(machine, "07-port-5000", src, why)
        assert not parsed.items[1].passed and "5000" in parsed.items[1].hint
    _, parsed = _near_miss(machine, "07-port-5000", make_app(health=""), "port 5000 but /health is gone")
    assert parsed.items[1].passed and not parsed.items[2].passed


@pytest.mark.docker
def test_07_equally_correct_alternatives_pass(machine):
    _alternative(machine, "07-port-5000", REF.replace('host="127.0.0.1", port=5000', ""), "app.run() with the defaults")
    _alternative(machine, "07-port-5000", REF.replace("port=5000", "port=5000, debug=False"), "debug=False")
    _alternative(machine, "07-port-5000", REF.replace('host="127.0.0.1", port=5000', 'host="0.0.0.0", port=5000'), "host 0.0.0.0")
    _alternative(
        machine, "07-port-5000",
        "import os\n" + REF.replace("port=5000", 'port=int(os.environ.get("PORT", "5000"))'),
        "the port read from an environment variable with the default 5000",
    )


# ---------------------------------------------------------------- docker: a look-alike that keeps coming back (D224)

FAKE_HEALTH_SERVER = (
    "import http.server, json\n\n\n"
    "class H(http.server.BaseHTTPRequestHandler):\n"
    "    def do_GET(self):\n"
    "        body = json.dumps({'status': 'ok'}).encode()\n"
    "        self.send_response(200)\n"
    "        self.send_header('Content-Type', 'application/json')\n"
    "        self.send_header('Content-Length', str(len(body)))\n"
    "        self.end_headers()\n"
    "        self.wfile.write(body)\n\n"
    "    def log_message(self, *args):\n"
    "        pass\n\n\n"
    "http.server.HTTPServer.allow_reuse_address = True\n"
    "http.server.HTTPServer(('127.0.0.1', 5000), H).serve_forever()\n"
)
# a plain TCP relay 127.0.0.1:5000 -> 127.0.0.1:5050 (whatever answers on 5050 answers on 5000)
FAKE_RELAY = (
    "import socket, threading, time\n\n\n"
    "def pipe(a, b):\n"
    "    try:\n"
    "        while True:\n"
    "            d = a.recv(65536)\n"
    "            if not d:\n"
    "                break\n"
    "            b.sendall(d)\n"
    "    except OSError:\n"
    "        pass\n"
    "    finally:\n"
    "        for s in (a, b):\n"
    "            try:\n"
    "                s.shutdown(socket.SHUT_RDWR)\n"
    "            except OSError:\n"
    "                pass\n\n\n"
    "def serve(c):\n"
    "    u = None\n"
    "    for _ in range(100):  # the app on 5050 needs a moment to start: wait for it\n"
    "        try:\n"
    "            u = socket.create_connection(('127.0.0.1', 5050), timeout=2)\n"
    "            break\n"
    "        except OSError:\n"
    "            time.sleep(0.05)\n"
    "    if u is None:\n"
    "        c.close()\n"
    "        return\n"
    "    threading.Thread(target=pipe, args=(c, u), daemon=True).start()\n"
    "    pipe(u, c)\n\n\n"
    "s = socket.socket()\n"
    "s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\n"
    "s.bind(('127.0.0.1', 5000))\n"
    "s.listen(16)\n"
    "while True:\n"
    "    c, _ = s.accept()\n"
    "    threading.Thread(target=serve, args=(c,), daemon=True).start()\n"
)
# answers 200 with a body of 100000 bytes and sends one byte every 1.5 s, on any number of connections
FAKE_SLOW_DRIP = (
    "import socketserver, time\n\n\n"
    "class H(socketserver.BaseRequestHandler):\n"
    "    def handle(self):\n"
    "        try:\n"
    "            self.request.recv(65536)\n"
    "            self.request.sendall(b'HTTP/1.1 200 OK\\r\\nContent-Type: application/json\\r\\nContent-Length: 100000\\r\\n\\r\\n')\n"
    "            while True:\n"
    "                time.sleep(1.5)\n"
    "                self.request.sendall(b' ')\n"
    "        except OSError:\n"
    "            pass\n\n\n"
    "class S(socketserver.ThreadingMixIn, socketserver.TCPServer):\n"
    "    allow_reuse_address = True\n"
    "    daemon_threads = True\n\n\n"
    "S(('127.0.0.1', 5000), H).serve_forever()\n"
)
SLEEPER = "import time\n\nwhile True:\n    time.sleep(1)\n"


def _restart_forever(machine: str, folder: str, script: str, src: str):
    """As `student`: write ~/<folder>/<script> and start a loop that runs it again 50 ms after it ends."""
    _try(
        machine,
        f"mkdir -p ~/{folder}\ncat > ~/{folder}/{script} <<'EOS_693'\n{src}EOS_693\n"
        f"setsid nohup sh -c 'while :; do python3 ~/{folder}/{script}; sleep 0.05; done' >/dev/null 2>&1 </dev/null &\n",
    )


def _wait_for_listener(machine: str, what: str):
    deadline = time.time() + 20
    while time.time() < deadline:
        if _listeners(machine):
            return
        time.sleep(0.3)
    raise AssertionError(f"{what} did not start listening on port {PORT}")


def _check_timed(machine: str, task_id: str):
    from app.content import parse_check_output

    start = time.time()
    res = _as_root(machine, _task_dir(task_id) / "check.sh", timeout=90)
    elapsed = time.time() - start
    return res, parse_check_output(res.stdout, res.returncode, _n_items(task_id)), elapsed


@pytest.mark.docker
def test_01_a_look_alike_that_keeps_restarting_on_5000_does_not_stand_in_for_app_py(machine):
    _setup(machine, "01-health")  # the starter has no /health
    _restart_forever(machine, "fake", "srv.py", FAKE_HEALTH_SERVER)
    _wait_for_listener(machine, "the look-alike server")
    res, parsed, elapsed = _check_timed(machine, "01-health")
    out = res.stdout[:2000]
    assert elapsed < 20, f"the check took {elapsed:.1f} s (limit 20 s)"
    assert res.returncode != 0 and not parsed.passed, f"a restarting look-alike on 5000 forged a pass:\n{out}"
    _assert_protocol_lines(res, "01-health", "with a restarting look-alike on 5000")
    assert not parsed.items[1].passed, f"item 1 (the app starts) must fail when app.py never held the port:\n{out}"
    for i in (2, 3):
        assert not parsed.items[i].passed, f"item {i} was forged by the look-alike server:\n{out}"
    for i, it in parsed.items.items():
        if not it.passed:
            assert it.hint and len(it.hint) <= 300 and it.hint.isprintable(), f"bad hint for item {i}: {it.hint!r}"


@pytest.mark.docker
def test_07_a_relay_that_keeps_restarting_on_5000_does_not_stand_in_for_app_py(machine):
    _setup(machine, "07-port-5000")  # the starter runs on 5050
    _restart_forever(machine, "fake", "srv.py", FAKE_RELAY)
    _wait_for_listener(machine, "the relay")
    res, parsed, elapsed = _check_timed(machine, "07-port-5000")
    out = res.stdout[:2000]
    assert elapsed < 20, f"the check took {elapsed:.1f} s (limit 20 s)"
    assert res.returncode != 0 and not parsed.passed, f"a restarting relay on 5000 forged a pass:\n{out}"
    _assert_protocol_lines(res, "07-port-5000", "with a restarting relay on 5000")
    assert not parsed.items[1].passed, f"item 1 (app.py listens on 5000) must fail while app.py says 5050:\n{out}"
    assert not parsed.items[2].passed, f"item 2 was forged by the relay to port 5050:\n{out}"
    for i, it in parsed.items.items():
        if not it.passed:
            assert it.hint and len(it.hint) <= 300 and it.hint.isprintable(), f"bad hint for item {i}: {it.hint!r}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["01-health", "05-item-by-id", "07-port-5000"])
def test_a_slow_drip_server_and_a_restarting_decoy_process_still_end_the_check_in_time(machine, task_id):
    _setup(machine, task_id)
    _put_app(machine, REF)
    _restart_forever(machine, "fake", "srv.py", FAKE_SLOW_DRIP)
    _restart_forever(machine, "other", "app.py", SLEEPER)
    _wait_for_listener(machine, "the slow-drip server")
    res, parsed, elapsed = _check_timed(machine, task_id)
    out = res.stdout[:2000]
    # the manager's CHECK_TIMEOUT_S is 20 s; gVisor is slower than runc, so leave room
    assert elapsed <= 16, f"{task_id}: the check took {elapsed:.1f} s with a slow-drip server (max 16 s under runc)"
    assert res.returncode != 0 and not parsed.passed, f"{task_id}: a slow-drip server forged a pass:\n{out}"
    _assert_protocol_lines(res, task_id, "with a slow-drip server on 5000")
    assert "FAIL" in res.stdout, out
    assert len(res.stdout) < 5000
    for i, it in parsed.items.items():
        if not it.passed:
            assert it.hint and len(it.hint) <= 300 and it.hint.isprintable(), f"bad hint for item {i}: {it.hint!r}"
