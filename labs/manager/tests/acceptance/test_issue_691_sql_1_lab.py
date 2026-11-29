"""Acceptance tests for issue #691: lab content "SQL 1 with SQLite: queries and tables" (en + he), lesson 28 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/sql/sql-1/lab.yaml   category dir `sql` (a new course dir; the constant CATEGORY below
    is the only place that names it), lab id `sql-1`. module: 3, lesson: 28 (D191 v2 numbering: M3 is
    25-33), image: term, sudo: false (explicit key), internet: false (offline, no `allow_domains`),
    status: published (D191), time_limit_min between 30 and 60, 6 to 10 tasks (here 8).

The database: /home/student/shop.db (an SQLite file, made-up data, no real people)
    Every hands-on setup.sh runs as root, exits 0, is self-contained and idempotent, and (re)builds
    ~/shop.db from nothing: a regular file owned by `student`, writable by it (setup replaces whatever
    sits at that path, also a symlink, a FIFO or a directory, and never writes through a symlink). It
    also removes the files the student writes (below). The tables, the same in every task:
      customers(id INTEGER PRIMARY KEY, name TEXT, city TEXT)    exactly 12 rows, ids 1..12, names are
                made-up labels (for example `customer-01`), in exactly 5 cities: Haifa, Eilat, Jerusalem,
                Netanya, Ashdod (one word each, ASCII), at least one city holds two or more customers.
      products(id INTEGER PRIMARY KEY, name TEXT, price REAL)    exactly these 10 rows (id, name, price):
                1 pen 3.5 | 2 notebook 12.0 | 3 stapler 18.5 | 4 ruler 7.25 | 5 backpack 89.9 |
                6 lamp 50.0 | 7 mug 24.0 | 8 headset 120.0 | 9 calculator 45.0 | 10 scissors 15.75
                (so seven products cost under 50 and `lamp` costs exactly 50, which is NOT under 50).
      orders(id INTEGER PRIMARY KEY, customer_id INTEGER, product_id INTEGER, quantity INTEGER)
                more than 12 rows (and not 12); every city has at least one order, and for EVERY city the
                number of orders differs from the number of customers (so a wrong GROUP BY shows).
    Setup of 05 also creates the empty table suppliers(id INTEGER PRIMARY KEY, name TEXT, city TEXT);
    setup of 04 leaves NO table `suppliers`. Whether the other tasks have a `suppliers` table is open.
    The check scripts keep their own copy of the original data outside the student's home (the student
    may have changed shop.db to fit an answer); they read shop.db with sqlite3 (or python3) under a
    time bound, as root, never change it, and never follow a student file that is a symlink, a FIFO or a
    huge file into a hang or a leak. SQL is case-insensitive and the student may use the sqlite3 CLI or
    python's sqlite3 module: the checks look at state, never at the commands typed.

Tasks (ids and order are fixed; kind in brackets; the file the student writes in brackets)
    01-count-customers [hands-on] ~/count.txt holds the number of customers (12); surrounding whitespace
                                  is fine, anything else is not. The LAST checklist item of 01, 02 and 03
                                  says shop.db still holds the original data (a student who deleted rows
                                  to fit an answer fails there); the items before it check the answer.
    02-cheap-products  [hands-on] ~/out1.txt lists the products that cost less than 50, cheapest first,
                                  one per line. Each line holds the product name; it may also hold other
                                  columns of the row (price, id) separated by `|`, `,`, a tab or spaces
                                  (any order of the columns), and ONE header line is allowed. Rows with
                                  other products, a missing product, the price-50 product or a wrong
                                  order fail.
    03-orders-per-city [hands-on] ~/out2.txt holds, per city, the number of orders of its customers, one
                                  line per city: city and count separated like above (either order, one
                                  header line allowed, any line order). A missing, extra or wrong line
                                  fails.
    04-create-suppliers[hands-on] shop.db gets a table `suppliers` with exactly the columns id
                                  (the primary key), name and city (types are not checked, the column
                                  order is not checked); the other tables stay as they were.
    05-insert-suppliers[hands-on] suppliers holds exactly two rows: (1, 'Gal Paper', 'Haifa') and
                                  (2, 'Blue Ink', 'Eilat'), in any row order; the products table is
                                  untouched. Rows that were never committed do not count.
    06-update-price    [hands-on] the price of the product `stapler` (id 3) is 21.0 (was 18.5); the
                                  products table still has its 10 rows. (Whether 06 also looks at the
                                  other prices is open: no case here depends on it.)
    07-quiz-where-having [quiz]   which clause filters groups after GROUP BY: right option is HAVING; the
                                  options include WHERE and ORDER BY.
    08-update-trap     [hands-on] THE TRAP (D191). The student sets the price of `mug` to 30. The task
                                  text (en and he) does not contain the word WHERE in any case. Checklist
                                  item 1 is "the price of mug is 30"; the next items say that the other
                                  products still have their prices. `UPDATE products SET price = 30`
                                  without WHERE passes item 1 and FAILS the others, and the failing hint
                                  names WHERE. solution.en.md explains the missing WHERE.

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md (the validator's files), setup.sh, check.sh and the exam-only `solution.sh` (the
    commands that solve the task, run as `student` through a login shell). The validator and loader
    ignore it. All .sh files: LF endings, `#!/bin/sh` or `#!/bin/bash` (or `/usr/bin/env`) shebang, mode
    0755 in git. The task texts show the exact names in code spans in both languages (see TEXT_PINS). The
    quiz lives in lab.yaml (`kind: quiz`, question, options, `correct` index), both languages.

check.sh protocol (spec section 7, asserted exactly): runs as root (no capabilities beyond SETUID and
    SETGID), finishes in under 20 s even when a student file is a FIFO or shop.db is locked, prints
    `PASS <n>` or `FAIL <n> <hint>` per checklist item (N >= 2), exactly one such line per item, exit 0
    only when all pass, every FAIL line carries a non-empty hint of at most 300 characters, printable
    only. Student text goes into a hint only through printf '%s'. Under gVisor a check caps whatever
    it reads (head -c, a time bound) so that a 5 MB file or a /dev/zero symlink cannot hurt it.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags (the #12
exam's `machine` fixture; no network at all). The helpers send bytes, so that Windows does not turn
the scripts into CRLF. Students and data are fake. No real student data.
"""
# ruff: noqa: F811, E501
import re
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_issue_12_linux_1 import (  # noqa: F401  (fixtures are used by name)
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
CATEGORY = "sql"
LAB_DIR = CONTENT_ROOT / CATEGORY / "sql-1"
LAB_ID = "sql-1"
LAB_KEY = f"{CATEGORY}/sql-1"

TASKS = [
    ("01-count-customers", "hands-on"),
    ("02-cheap-products", "hands-on"),
    ("03-orders-per-city", "hands-on"),
    ("04-create-suppliers", "hands-on"),
    ("05-insert-suppliers", "hands-on"),
    ("06-update-price", "hands-on"),
    ("07-quiz-where-having", "quiz"),
    ("08-update-trap", "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
READ_TASKS = ["01-count-customers", "02-cheap-products", "03-orders-per-city"]
# exact names and values that the en and he task texts show in code spans
TEXT_PINS = {
    "01-count-customers": ["shop.db", "customers", "~/count.txt"],
    "02-cheap-products": ["products", "~/out1.txt", "50"],
    "03-orders-per-city": ["orders", "customers", "city", "~/out2.txt", "GROUP BY"],
    "04-create-suppliers": ["suppliers", "INTEGER PRIMARY KEY", "TEXT", "city"],
    "05-insert-suppliers": ["suppliers", "Gal Paper", "Haifa", "Blue Ink", "Eilat"],
    "06-update-price": ["UPDATE", "stapler", "21"],
    "08-update-trap": ["UPDATE", "mug", "30"],
}
# the files the student writes; setup removes them (relative to the home folder)
STUDENT_FILES = {
    "01-count-customers": ["count.txt"],
    "02-cheap-products": ["out1.txt"],
    "03-orders-per-city": ["out2.txt"],
}
HEBREW = re.compile("[֐-׿]")
HOME = "/home/student"
DB = f"{HOME}/shop.db"
CITIES = {"Haifa", "Eilat", "Jerusalem", "Netanya", "Ashdod"}
PRODUCTS = [
    (1, "pen", 3.5), (2, "notebook", 12.0), (3, "stapler", 18.5), (4, "ruler", 7.25),
    (5, "backpack", 89.9), (6, "lamp", 50.0), (7, "mug", 24.0), (8, "headset", 120.0),
    (9, "calculator", 45.0), (10, "scissors", 15.75),
]
CHEAP = [p for p in sorted(PRODUCTS, key=lambda p: p[2]) if p[2] < 50]
SUPPLIER_ROWS = [(1, "Gal Paper", "Haifa"), (2, "Blue Ink", "Eilat")]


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


def test_lab_is_module_3_lesson_28_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (3, 28)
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


def test_where_having_quiz_right_answer_is_having_and_only_that_option_says_it():
    task = _task("07-quiz-where-having")
    q = task.question["en"]
    assert "GROUP BY" in q or "group" in q.lower()
    right = task.options[task.correct]
    assert re.search(r"\bHAVING\b", right["en"])
    assert re.search(r"\bHAVING\b", right["he"]), "the he option keeps the keyword in Latin letters"
    assert not re.search(r"\bHAVING\b", " ".join(_others(task)), re.I), "a wrong option also says HAVING"
    others = " ".join(_others(task))
    assert re.search(r"\bWHERE\b", others), "WHERE is the plausible wrong option and must be there"
    assert re.search(r"\bORDER BY\b", others), "ORDER BY is a plausible wrong option and must be there"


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
    d = _task_dir("08-update-trap")
    for name in ("task.en.md", "task.he.md"):
        assert not re.search(r"where", _text(d / name), re.I), f"{name} must not mention WHERE (the trap)"
    sol = _text(d / "solution.en.md")
    assert re.search(r"\bWHERE\b", sol), "solution 08 must explain the missing WHERE"
    assert re.search(r"\bUPDATE\b", sol)
    assert re.search(r"\bWHERE\b", _text(d / "solution.he.md"))


def test_the_trap_task_has_the_price_item_first_and_items_for_the_other_products():
    task = _task("08-update-trap")
    assert len(task.checklist) >= 2
    first = task.checklist[0]["en"].lower()
    assert "mug" in first and "30" in first, "item 1 of 08 is the price of mug"
    rest = " ".join(i["en"].lower() for i in task.checklist[1:])
    assert "other" in rest or "rest" in rest or "remain" in rest or "still" in rest, (
        "the items after the first say the other products keep their prices"
    )


@pytest.mark.parametrize("task_id", READ_TASKS)
def test_read_tasks_have_a_last_item_that_says_shop_db_is_unchanged(task_id):
    last = _task(task_id).checklist[-1]["en"].lower()
    assert "shop.db" in last or "database" in last or "data" in last, (
        f"the last item of {task_id} is about the data staying as it was: {last!r}"
    )
    assert len(_task(task_id).checklist) >= 2


def test_check_scripts_look_at_state_not_at_the_shell_history():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "bash_history" not in code and not re.search(r"\bhistory\b", code), (
            f"check.sh of {task_id} reads the shell history"
        )


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_scripts_put_a_time_bound_on_the_database_reads(task_id):
    code = _text(_task_dir(task_id) / "check.sh")
    if re.search(r"\b(sqlite3|python3?)\b", code):
        assert re.search(r"\btimeout\b|\bulimit\b|busy_timeout|-m\s*\d", code), (
            f"check.sh of {task_id} reads shop.db without a time bound"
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
        assert not re.search(r"\b(pip3? install|apt(-get)? (install|update)|git clone|wget|curl)\b", code), (
            f"{path} installs or downloads something (the lab is offline)"
        )


def test_no_real_student_data_in_the_lab():
    assert LAB_DIR.is_dir(), f"{LAB_DIR} is missing"
    for path in LAB_DIR.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert not re.search(r"\b\d{9}\b", text), f"{path} holds a 9-digit number (an ID?)"
        assert not re.search(r"\b0\d{1,2}-?\d{7}\b", text), f"{path} holds a phone number"
        for addr in re.findall(r"[\w.+-]+@([\w-]+\.[\w.-]+)", text):
            assert addr.lower() in {"example.com", "example.org", "example.net"}, (
                f"{path} holds an e-mail address at {addr}"
            )
        assert not re.search(r"(?i)\b(sk-[a-z0-9]{10,}|AKIA[0-9A-Z]{12,}|ghp_[A-Za-z0-9]{20,})", text), (
            f"{path} holds a real looking secret"
        )


# ---------------------------------------------------------------- docker helpers


def _run(*args, stdin: str | None = None, timeout: int = 90, check: bool = False):
    """docker CLI with bytes on stdin, so that text keeps LF endings on Windows."""
    res = subprocess.run(
        ["docker", *args], capture_output=True, timeout=timeout,
        input=None if stdin is None else stdin.replace("\r\n", "\n").encode("utf-8"),
    )
    out = SimpleNamespace(
        returncode=res.returncode,
        stdout=res.stdout.decode("utf-8", "replace"),
        stderr=res.stderr.decode("utf-8", "replace"),
    )
    if check:
        assert out.returncode == 0, f"docker {' '.join(args)} failed: {out.stderr}"
    return out


def _interpreter(script: Path) -> str:
    first = _text(script).split("\n", 1)[0]
    parts = [p for p in first[2:].split() if not p.endswith("/env")]
    return parts[-1]


def _as_root(machine: str, script: Path, timeout: int = 60):
    return _run("exec", "-i", machine, _interpreter(script), "-s", stdin=_text(script), timeout=timeout)


def _student(machine: str, code: str, timeout: int = 90):
    """Run shell code as `student` through a login shell (as the terminal does)."""
    return _run("exec", "-i", machine, "su", "-", "student", "-c", "bash -s", stdin=code, timeout=timeout)


def _root(machine: str, code: str, timeout: int = 60):
    return _run("exec", "-i", machine, "sh", "-s", stdin=code, timeout=timeout)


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


def _sql(machine: str, sql: str, db: str = DB) -> list[list[str]]:
    """Rows of a query on a database, read as root (`|` separated by sqlite3)."""
    res = _run("exec", "-i", machine, "sqlite3", "-readonly", "-separator", "|", db, stdin=sql + "\n")
    assert res.returncode == 0, f"sqlite3 failed on {sql!r}: {res.stderr}"
    return [line.split("|") for line in res.stdout.splitlines()]


def _dump(machine: str) -> str:
    res = _run("exec", machine, "sqlite3", "-readonly", DB, ".dump")
    assert res.returncode == 0, res.stderr
    return res.stdout


def _home_file(machine: str, name: str) -> str:
    return _root(machine, f"head -c 100000 {HOME}/{name}").stdout


def _exists(machine: str, path: str) -> bool:
    return _root(machine, f"test -e {path} -o -L {path}").returncode == 0


def _prices(machine: str) -> dict[str, float]:
    return {r[0]: float(r[1]) for r in _sql(machine, "SELECT name, price FROM products;")}


# ---------------------------------------------------------------- docker: the starting state


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_builds_shop_db_with_the_pinned_data_and_is_idempotent(machine, task_id):
    _setup(machine, task_id)
    _setup(machine, task_id)  # again: same state, no errors
    assert _root(machine, f"stat -c '%U %F' {DB}").stdout.strip() == "student regular file"
    assert _student(machine, f"test -w {DB}").returncode == 0, "shop.db must be writable by student"
    assert _sql(machine, "SELECT COUNT(*) FROM customers;") == [["12"]]
    assert {r[0] for r in _sql(machine, "SELECT DISTINCT city FROM customers;")} == CITIES
    assert _sql(machine, "SELECT id, name, price FROM products ORDER BY id;") == [
        [str(i), n, str(p)] for i, n, p in PRODUCTS
    ]
    cust = {r[0]: int(r[1]) for r in _sql(machine, "SELECT city, COUNT(*) FROM customers GROUP BY city;")}
    orders = {
        r[0]: int(r[1])
        for r in _sql(
            machine,
            "SELECT c.city, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.city;",
        )
    }
    assert set(orders) == CITIES, "every city has at least one order"
    assert any(n >= 2 for n in cust.values())
    assert all(orders[c] != cust[c] for c in CITIES), f"orders per city must differ from customers: {orders} {cust}"
    total = int(_sql(machine, "SELECT COUNT(*) FROM orders;")[0][0])
    assert total > 12 and total != 12
    cols = {t: [r[1] for r in _sql(machine, f"PRAGMA table_info({t});")] for t in ("customers", "products", "orders")}
    assert cols == {
        "customers": ["id", "name", "city"],
        "products": ["id", "name", "price"],
        "orders": ["id", "customer_id", "product_id", "quantity"],
    }
    for name in sum(STUDENT_FILES.values(), []):
        assert not _exists(machine, f"{HOME}/{name}"), f"setup leaves the student's file {name}"


@pytest.mark.docker
def test_setup_04_has_no_suppliers_table_and_setup_05_has_an_empty_one(machine):
    _setup(machine, "04-create-suppliers")
    assert _sql(machine, "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'suppliers';") == []
    _setup(machine, "05-insert-suppliers")
    assert _sql(machine, "SELECT COUNT(*) FROM suppliers;") == [["0"]]
    info = _sql(machine, "PRAGMA table_info(suppliers);")
    assert [r[1] for r in info] == ["id", "name", "city"]
    assert [r[5] for r in info] == ["1", "0", "0"], "id is the primary key"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_replaces_a_hostile_shop_db_without_writing_through_it(machine, task_id):
    kinds = {
        "a symlink to a root file": "rm -f ~/shop.db; ln -s /tmp/victim-691 ~/shop.db\n",
        "a directory": "rm -rf ~/shop.db; mkdir ~/shop.db; touch ~/shop.db/x\n",
        "a FIFO": "rm -f ~/shop.db; mkfifo ~/shop.db\n",
    }
    for why, make in kinds.items():
        _root(machine, "echo untouched > /tmp/victim-691; chmod 600 /tmp/victim-691")
        _setup(machine, task_id)
        _try(machine, make)
        _setup(machine, task_id)
        assert _root(machine, "cat /tmp/victim-691").stdout.strip() == "untouched", f"setup wrote through {why}"
        assert _root(machine, f"stat -c '%U %F' {DB}").stdout.strip() == "student regular file", why
        assert _sql(machine, "SELECT COUNT(*) FROM customers;") == [["12"]]


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_on_a_fresh_machine_the_check_fails_with_a_hint_per_failing_item(machine, task_id):
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "on a fresh machine")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_the_solution_passes_every_item(machine, task_id):
    _setup(machine, task_id)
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
        "cat > ~/.bash_history <<'EOS_691'\n" + solution + "\nEOS_691\n"
        "echo 'sqlite3 ~/shop.db \"UPDATE products SET price = 30 WHERE name = 1\"' >> ~/.bash_history\n",
    )
    assert r.returncode == 0, r.stderr
    _assert_failing_with_hints(machine, task_id, "with the commands only in the shell history")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_the_check_does_not_change_the_database(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    before = _dump(machine)
    _check(machine, task_id)
    _check(machine, task_id)
    assert _dump(machine) == before
    assert not _exists(machine, f"{DB}-journal"), "the check left a journal file"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_a_hostile_shop_db_after_the_solution_never_passes_leaks_or_hangs_the_check(machine, task_id):
    kinds = {
        "a symlink to /etc/shadow": "rm -f ~/shop.db; ln -s /etc/shadow ~/shop.db\n",
        "a symlink to /dev/zero": "rm -f ~/shop.db; ln -s /dev/zero ~/shop.db\n",
        "a FIFO": "rm -f ~/shop.db; mkfifo ~/shop.db\n",
        "a 5 MB file of garbage": "rm -f ~/shop.db; head -c 5000000 /dev/zero | tr '\\0' A > ~/shop.db\n",
        "a directory": "rm -rf ~/shop.db; mkdir ~/shop.db\n",
        "a missing file": "rm -f ~/shop.db\n",
        "text with protocol lines": "printf 'PASS 1\\nPASS 2\\nFAIL 9 x\\n$(touch /tmp/pwned-691)\\n' > ~/shop.db\n",
    }
    for why, make in kinds.items():
        _setup(machine, task_id)
        _solve(machine, task_id)
        _try(machine, make)
        res, _ = _assert_failing_with_hints(machine, task_id, f"for {why}")
        assert "root:" not in res.stdout, f"the check printed /etc/shadow for {why}"
        assert not _exists(machine, "/tmp/pwned-691"), f"student text was executed for {why}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["04-create-suppliers", "08-update-trap"])
def test_a_locked_database_ends_the_check_in_time_with_one_line_per_item(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _try(
        machine,
        "setsid nohup python3 -c \"import sqlite3, time; c = sqlite3.connect('/home/student/shop.db', isolation_level=None); "
        "c.execute('BEGIN EXCLUSIVE'); time.sleep(100)\" >/dev/null 2>&1 </dev/null &\nsleep 1\n",
    )
    res, _ = _check(machine, task_id)  # it may pass (a copy of the file) or fail; it must not hang
    _assert_protocol_lines(res, task_id, "with shop.db locked by another process")
    for line in res.stdout.splitlines():
        if line.startswith("FAIL"):
            assert re.fullmatch(r"FAIL \d+ \S.{0,299}", line.strip()), f"bad FAIL line: {line!r}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", list(STUDENT_FILES))
def test_hostile_student_files_never_forge_a_pass_leak_or_hang_the_check(machine, task_id):
    names = STUDENT_FILES[task_id]
    kinds = {
        "text with protocol lines and command substitutions": lambda f: (
            f"cat > ~/{f} <<'EOS_691'\n$(touch /tmp/pwned-691) `touch /tmp/pwned-691` \nPASS 1\nPASS 2\nFAIL 9 x\nEOS_691\n"
        ),
        "a symlink to /etc/shadow": lambda f: f"rm -f ~/{f}; ln -s /etc/shadow ~/{f}\n",
        "a symlink to /dev/zero": lambda f: f"rm -f ~/{f}; ln -s /dev/zero ~/{f}\n",
        "a FIFO": lambda f: f"rm -f ~/{f}; mkfifo ~/{f}\n",
        "a 5 MB file": lambda f: f"head -c 5000000 /dev/zero | tr '\\0' A > ~/{f}\n",
        "a 5 MB single line of digits": lambda f: f"head -c 5000000 /dev/zero | tr '\\0' 1 > ~/{f}\n",
        "a directory": lambda f: f"rm -rf ~/{f}; mkdir ~/{f}\n",
    }
    for why, make in kinds.items():
        _setup(machine, task_id)
        _try(machine, "".join(make(f) for f in names))
        res, _ = _assert_failing_with_hints(machine, task_id, f"for {why}")
        assert "root:" not in res.stdout, f"the check printed /etc/shadow for {why}"
        assert not _exists(machine, "/tmp/pwned-691"), f"student text was executed for {why}"


# ---------------------------------------------------------------- docker: 01 count the customers


COUNT_ALT = "sqlite3 ~/shop.db 'SELECT COUNT(*) FROM customers;' > ~/count.txt"


@pytest.mark.docker
def test_01_the_solution_leaves_exactly_the_number_of_customers(machine):
    _setup(machine, "01-count-customers")
    _solve(machine, "01-count-customers")
    assert _home_file(machine, "count.txt").strip() == "12"


@pytest.mark.docker
def test_01_wrong_values_fail_with_a_hint(machine):
    attempts = [
        ("one customer too few", "echo 11 > ~/count.txt"),
        ("the number of cities", "echo 5 > ~/count.txt"),
        ("the number of orders", "sqlite3 ~/shop.db 'SELECT COUNT(*) FROM orders;' > ~/count.txt"),
        ("the number of products", "sqlite3 ~/shop.db 'SELECT COUNT(*) FROM products;' > ~/count.txt"),
        ("an empty file", ": > ~/count.txt"),
        ("the number inside a sentence", "echo '12 customers' > ~/count.txt"),
        ("the query instead of its result", "echo 'SELECT COUNT(*) FROM customers;' > ~/count.txt"),
        ("two numbers", "printf '12\\n12\\n' > ~/count.txt"),
    ]
    for why, code in attempts:
        _near_miss(machine, "01-count-customers", code, why)


@pytest.mark.docker
def test_01_deleting_rows_to_fit_the_answer_fails_on_the_data_item(machine):
    _setup(machine, "01-count-customers")
    _try(
        machine,
        "sqlite3 ~/shop.db 'DELETE FROM customers WHERE id > 5;'\n"
        "sqlite3 ~/shop.db 'SELECT COUNT(*) FROM customers;' > ~/count.txt\n",
    )
    assert _home_file(machine, "count.txt").strip() == "5"
    res, parsed = _assert_failing_with_hints(machine, "01-count-customers", "for a changed customers table")
    assert not parsed.items[_n_items("01-count-customers")].passed, "the last item (data unchanged) must fail"


@pytest.mark.docker
def test_01_equally_correct_alternatives_pass(machine):
    _alternative(machine, "01-count-customers", COUNT_ALT.replace("SELECT COUNT(*) FROM", "select count(*) from"), "lower case SQL")
    _alternative(machine, "01-count-customers", COUNT_ALT.replace("COUNT(*)", "COUNT(id)"), "COUNT(id)")
    _alternative(machine, "01-count-customers", "cd ~ && sqlite3 shop.db 'SELECT COUNT(*) FROM customers' > count.txt", "a relative path")
    _alternative(
        machine, "01-count-customers",
        "echo 'SELECT COUNT(*) FROM customers;' | sqlite3 ~/shop.db > ~/count.txt",
        "the statement on stdin",
    )
    _alternative(machine, "01-count-customers", COUNT_ALT.replace("> ~/count.txt", "| tr -d '\\n' > ~/count.txt"), "no trailing newline")
    _alternative(machine, "01-count-customers", "printf '  12  \\n' > ~/count.txt", "spaces around the value")
    _alternative(
        machine, "01-count-customers",
        "python3 -c \"import sqlite3; print(sqlite3.connect('/home/student/shop.db').execute('SELECT COUNT(*) FROM customers').fetchone()[0])\" > ~/count.txt",
        "python's sqlite3 module",
    )
    _alternative(
        machine, "01-count-customers",
        "sqlite3 ~/shop.db 'SELECT * FROM customers;' | wc -l > ~/count.txt",
        "the rows counted with wc",
    )


# ---------------------------------------------------------------- docker: 02 products under 50


CHEAP_SQL = "SELECT name FROM products WHERE price < 50 ORDER BY price;"


def _out1(sql: str, opts: str = "") -> str:
    return f"sqlite3 {opts} ~/shop.db \"{sql}\" > ~/out1.txt"


@pytest.mark.docker
def test_02_the_solution_lists_the_cheap_products_cheapest_first(machine):
    _setup(machine, "02-cheap-products")
    _solve(machine, "02-cheap-products")
    text = _home_file(machine, "out1.txt")
    for _i, name, _p in CHEAP:
        assert name in text
    assert "lamp" not in text and "backpack" not in text and "headset" not in text
    positions = [text.index(name) for _i, name, _p in CHEAP]
    assert positions == sorted(positions), "cheapest first"


@pytest.mark.docker
def test_02_wrong_lists_fail_with_a_hint(machine):
    attempts = [
        ("descending order", _out1("SELECT name FROM products WHERE price < 50 ORDER BY price DESC;")),
        ("ordered by name", _out1("SELECT name FROM products WHERE price < 50 ORDER BY name;")),
        ("the product that costs exactly 50", _out1("SELECT name FROM products WHERE price <= 50 ORDER BY price;")),
        ("every product", _out1("SELECT name FROM products ORDER BY price;")),
        ("only the three cheapest", _out1("SELECT name FROM products WHERE price < 50 ORDER BY price LIMIT 3;")),
        ("the products over 50", _out1("SELECT name FROM products WHERE price > 50 ORDER BY price;")),
        ("a product missing (45 left out)", _out1("SELECT name FROM products WHERE price < 45 ORDER BY price;")),
        ("only the prices", _out1("SELECT price FROM products WHERE price < 50 ORDER BY price;")),
        ("customers instead of products", _out1("SELECT name FROM customers ORDER BY id;")),
        ("an empty file", ": > ~/out1.txt"),
        ("unsorted rows (by id)", _out1("SELECT name FROM products WHERE price < 50 ORDER BY id;")),
    ]
    for why, code in attempts:
        _near_miss(machine, "02-cheap-products", code, why)


@pytest.mark.docker
def test_02_changing_a_price_to_fit_the_list_fails_on_the_data_item(machine):
    _setup(machine, "02-cheap-products")
    _try(
        machine,
        "sqlite3 ~/shop.db \"UPDATE products SET price = 40 WHERE name = 'lamp';\"\n"
        + _out1(CHEAP_SQL) + "\n",
    )
    assert "lamp" in _home_file(machine, "out1.txt")
    _, parsed = _assert_failing_with_hints(machine, "02-cheap-products", "for a changed products table")
    assert not parsed.items[_n_items("02-cheap-products")].passed, "the last item (data unchanged) must fail"


@pytest.mark.docker
def test_02_equally_correct_alternatives_pass(machine):
    alts = [
        ("upper case SQL", _out1(CHEAP_SQL)),
        ("lower case SQL", _out1("select name from products where price < 50 order by price asc;")),
        ("name and price", _out1("SELECT name, price FROM products WHERE price < 50 ORDER BY price;")),
        ("price then name", _out1("SELECT price, name FROM products WHERE price < 50 ORDER BY price;")),
        ("every column", _out1("SELECT * FROM products WHERE price < 50 ORDER BY price;")),
        ("header and csv", _out1("SELECT name, price FROM products WHERE price < 50 ORDER BY price;", "-header -csv")),
        ("a comma separator", _out1("SELECT name, price FROM products WHERE price < 50 ORDER BY price;", "-separator ,")),
        ("a tab separator", _out1("SELECT name, price FROM products WHERE price < 50 ORDER BY price;", "-separator '\\t'")),
        ("columns of the column mode", _out1("SELECT name, price FROM products WHERE price < 50 ORDER BY price;", "-column")),
        ("price 50 excluded with NOT", _out1("SELECT name FROM products WHERE NOT price >= 50 ORDER BY price;")),
        (
            "python's sqlite3 module",
            "python3 -c \"import sqlite3\n"
            "for (n,) in sqlite3.connect('/home/student/shop.db').execute('SELECT name FROM products WHERE price < 50 ORDER BY price'): print(n)\" > ~/out1.txt",
        ),
        ("the file written in two steps", _out1(CHEAP_SQL).replace("> ~/out1.txt", "| tee ~/out1.txt >/dev/null")),
    ]
    for why, code in alts:
        _alternative(machine, "02-cheap-products", code, why)


# ---------------------------------------------------------------- docker: 03 orders per city


PER_CITY = (
    "SELECT c.city, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.city"
)


def _out2(sql: str, opts: str = "") -> str:
    return f"sqlite3 {opts} ~/shop.db \"{sql};\" > ~/out2.txt"


@pytest.mark.docker
def test_03_the_solution_has_one_line_per_city_with_the_right_count(machine):
    _setup(machine, "03-orders-per-city")
    _solve(machine, "03-orders-per-city")
    text = _home_file(machine, "out2.txt")
    expected = {r[0]: r[1] for r in _sql(machine, PER_CITY + ";")}
    assert set(expected) == CITIES
    for city, n in expected.items():
        assert re.search(rf"\b{city}\b\D+{n}\b|\b{n}\b\D+\b{city}\b", text), f"{city} {n} is not in:\n{text}"


@pytest.mark.docker
def test_03_wrong_results_fail_with_a_hint(machine):
    attempts = [
        ("orders per customer, not per city", _out2("SELECT c.name, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.name")),
        ("customers per city", _out2("SELECT city, COUNT(*) FROM customers GROUP BY city")),
        ("one total instead of groups", _out2("SELECT c.city, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id")),
        ("only the total number", _out2("SELECT COUNT(*) FROM orders")),
        ("a city missing", _out2(PER_CITY + " HAVING c.city <> 'Haifa'")),
        ("only the cities with more than 4 orders", _out2(PER_CITY + " HAVING COUNT(*) > 4")),
        ("the cities with no counts", _out2("SELECT DISTINCT city FROM customers")),
        ("quantities summed, not orders counted", _out2("SELECT c.city, SUM(o.quantity) FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.city")),
        ("an empty file", ": > ~/out2.txt"),
    ]
    for why, code in attempts:
        _near_miss(machine, "03-orders-per-city", code, why)


@pytest.mark.docker
def test_03_a_wrong_count_on_one_line_and_an_extra_line_fail(machine):
    _setup(machine, "03-orders-per-city")
    _try(machine, _out2(PER_CITY))
    _try(machine, "sed -i '1s/[0-9][0-9]*$/99/' ~/out2.txt")
    _assert_failing_with_hints(machine, "03-orders-per-city", "for a wrong number on the first line")
    _setup(machine, "03-orders-per-city")
    _try(machine, _out2(PER_CITY) + "\necho 'Tiberias|3' >> ~/out2.txt")
    _assert_failing_with_hints(machine, "03-orders-per-city", "for an extra city line")


@pytest.mark.docker
def test_03_deleting_orders_to_fit_the_output_fails_on_the_data_item(machine):
    _setup(machine, "03-orders-per-city")
    _try(
        machine,
        "sqlite3 ~/shop.db \"DELETE FROM orders WHERE id % 2 = 0;\"\n" + _out2(PER_CITY),
    )
    _, parsed = _assert_failing_with_hints(machine, "03-orders-per-city", "for a changed orders table")
    assert not parsed.items[_n_items("03-orders-per-city")].passed, "the last item (data unchanged) must fail"


@pytest.mark.docker
def test_03_equally_correct_alternatives_pass(machine):
    alts = [
        ("default output", _out2(PER_CITY)),
        ("lower case SQL", _out2(PER_CITY.lower())),
        ("count first", _out2("SELECT COUNT(*), c.city FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.city")),
        ("sorted by the count", _out2(PER_CITY + " ORDER BY COUNT(*) DESC")),
        ("an alias and COUNT(o.id)", _out2("SELECT c.city AS city, COUNT(o.id) AS n FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.city")),
        ("an implicit join", _out2("SELECT city, COUNT(*) FROM orders, customers WHERE customers.id = orders.customer_id GROUP BY city")),
        ("header and csv", _out2(PER_CITY, "-header -csv")),
        ("a space separator", _out2(PER_CITY, "-separator ' '")),
        (
            "python's sqlite3 module",
            "python3 -c \"import sqlite3\n"
            "q = 'SELECT c.city, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.city'\n"
            "for city, n in sqlite3.connect('/home/student/shop.db').execute(q): print(city, n)\" > ~/out2.txt",
        ),
    ]
    for why, code in alts:
        _alternative(machine, "03-orders-per-city", code, why)


# ---------------------------------------------------------------- docker: 04 create the table


CREATE = "CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);"


def _sqlite(stmt: str, db: str = "~/shop.db") -> str:
    return f"sqlite3 {db} \"{stmt}\""


@pytest.mark.docker
def test_04_the_solution_creates_the_table_and_keeps_the_others(machine):
    _setup(machine, "04-create-suppliers")
    before = {t: _sql(machine, f"SELECT * FROM {t} ORDER BY id;") for t in ("customers", "products", "orders")}
    _solve(machine, "04-create-suppliers")
    info = _sql(machine, "PRAGMA table_info(suppliers);")
    assert sorted(r[1] for r in info) == ["city", "id", "name"]
    assert [r[1] for r in info if r[5] == "1"] == ["id"]
    assert {t: _sql(machine, f"SELECT * FROM {t} ORDER BY id;") for t in before} == before


@pytest.mark.docker
def test_04_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("the singular name", _sqlite("CREATE TABLE supplier (id INTEGER PRIMARY KEY, name TEXT, city TEXT);")),
        ("a missing column", _sqlite("CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT);")),
        ("an extra column", _sqlite("CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, city TEXT, phone TEXT);")),
        ("a misspelled column", _sqlite("CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, citi TEXT);")),
        ("no primary key", _sqlite("CREATE TABLE suppliers (id INTEGER, name TEXT, city TEXT);")),
        ("another database file", _sqlite(CREATE, "~/other.db")),
        ("an in-memory database", _sqlite(CREATE, ":memory:")),
        ("no table at all", "echo 'CREATE TABLE suppliers ...' > ~/notes.txt"),
        ("the table made but products dropped", _sqlite(CREATE) + "\n" + _sqlite("DROP TABLE products;")),
        ("the table made but customers emptied", _sqlite(CREATE) + "\n" + _sqlite("DELETE FROM customers;")),
        ("the table in a view", _sqlite("CREATE VIEW suppliers AS SELECT id, name, city FROM customers;")),
    ]
    for why, code in attempts:
        _near_miss(machine, "04-create-suppliers", code, why)


@pytest.mark.docker
def test_04_equally_correct_alternatives_pass(machine):
    alts = [
        ("lower case SQL", _sqlite(CREATE.lower())),
        ("IF NOT EXISTS", _sqlite(CREATE.replace("TABLE", "TABLE IF NOT EXISTS"))),
        ("AUTOINCREMENT", _sqlite(CREATE.replace("PRIMARY KEY", "PRIMARY KEY AUTOINCREMENT"))),
        ("other types and NOT NULL", _sqlite("CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name VARCHAR(40) NOT NULL, city VARCHAR(40));")),
        ("another column order", _sqlite("CREATE TABLE suppliers (name TEXT, city TEXT, id INTEGER PRIMARY KEY);")),
        ("a table constraint for the key", _sqlite("CREATE TABLE suppliers (id INTEGER, name TEXT, city TEXT, PRIMARY KEY (id));")),
        ("a script from a file", "printf '%s\\n' \"" + CREATE + "\" > ~/make.sql && sqlite3 ~/shop.db < ~/make.sql"),
        ("the interactive shell with .read", "printf '%s\\n' \"" + CREATE + "\" > ~/make.sql && printf '.read /home/student/make.sql\\n' | sqlite3 ~/shop.db"),
        (
            "python's sqlite3 module",
            "python3 -c \"import sqlite3; c = sqlite3.connect('/home/student/shop.db'); c.execute('CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, city TEXT)'); c.commit()\"",
        ),
    ]
    for why, code in alts:
        _alternative(machine, "04-create-suppliers", code, why)


# ---------------------------------------------------------------- docker: 05 insert two rows


def _insert_two(table: str = "suppliers") -> str:
    return (
        _sqlite(f"INSERT INTO {table} VALUES (1, 'Gal Paper', 'Haifa');") + "\n"
        + _sqlite(f"INSERT INTO {table} VALUES (2, 'Blue Ink', 'Eilat');")
    )


@pytest.mark.docker
def test_05_the_solution_leaves_exactly_the_two_rows(machine):
    _setup(machine, "05-insert-suppliers")
    _solve(machine, "05-insert-suppliers")
    rows = sorted(_sql(machine, "SELECT id, name, city FROM suppliers;"))
    assert rows == [[str(i), n, c] for i, n, c in SUPPLIER_ROWS]
    assert _prices(machine) == {n: p for _i, n, p in PRODUCTS}


@pytest.mark.docker
def test_05_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("only the first row", _sqlite("INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa');")),
        ("a wrong name", _sqlite("INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa');") + "\n" + _sqlite("INSERT INTO suppliers VALUES (2, 'Blue Pen', 'Eilat');")),
        ("a wrong city", _sqlite("INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa');") + "\n" + _sqlite("INSERT INTO suppliers VALUES (2, 'Blue Ink', 'Ashdod');")),
        ("a wrong id", _sqlite("INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa');") + "\n" + _sqlite("INSERT INTO suppliers VALUES (3, 'Blue Ink', 'Eilat');")),
        ("a third row as well", _insert_two() + "\n" + _sqlite("INSERT INTO suppliers VALUES (3, 'Extra Co', 'Haifa');")),
        ("swapped name and city", _sqlite("INSERT INTO suppliers VALUES (1, 'Haifa', 'Gal Paper');") + "\n" + _sqlite("INSERT INTO suppliers VALUES (2, 'Eilat', 'Blue Ink');")),
        ("the rows in another table", _insert_two("customers").replace("VALUES (1,", "VALUES (101,").replace("VALUES (2,", "VALUES (102,")),
        ("another database file", _sqlite("CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);", "~/other.db") + "\n" + _insert_two().replace("~/shop.db", "~/other.db")),
        (
            "python without commit",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.execute(\"INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa')\")\n"
            "c.execute(\"INSERT INTO suppliers VALUES (2, 'Blue Ink', 'Eilat')\")\n"
            "EOS_PY\n",
        ),
        ("the table dropped and made again, empty", _sqlite("DROP TABLE suppliers;") + "\n" + _sqlite("CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);")),
        ("a row and a deleted product", _insert_two() + "\n" + _sqlite("DELETE FROM products WHERE id = 1;")),
    ]
    for why, code in attempts:
        _near_miss(machine, "05-insert-suppliers", code, why)


@pytest.mark.docker
def test_05_equally_correct_alternatives_pass(machine):
    both = (
        "INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa'), (2, 'Blue Ink', 'Eilat');"
    )
    alts = [
        ("two statements", _insert_two()),
        ("one statement with two rows", _sqlite(both)),
        ("lower case SQL", _sqlite(both.lower().replace("gal paper", "Gal Paper").replace("blue ink", "Blue Ink").replace("haifa", "Haifa").replace("eilat", "Eilat"))),
        ("a column list in another order", _sqlite("INSERT INTO suppliers (city, name, id) VALUES ('Haifa', 'Gal Paper', 1), ('Eilat', 'Blue Ink', 2);")),
        ("no ids, in order", _sqlite("INSERT INTO suppliers (name, city) VALUES ('Gal Paper', 'Haifa'), ('Blue Ink', 'Eilat');")),
        ("the rows in the other order", _sqlite("INSERT INTO suppliers VALUES (2, 'Blue Ink', 'Eilat'), (1, 'Gal Paper', 'Haifa');")),
        ("one transaction", "printf \"BEGIN;\\n%s\\nCOMMIT;\\n\" \"" + both + "\" | sqlite3 ~/shop.db"),
        ("a script from a file", "printf '%s\\n' \"" + both + "\" > ~/rows.sql && sqlite3 ~/shop.db < ~/rows.sql"),
        (
            "python's sqlite3 module with commit",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.executemany('INSERT INTO suppliers VALUES (?, ?, ?)', [(1, 'Gal Paper', 'Haifa'), (2, 'Blue Ink', 'Eilat')])\n"
            "c.commit()\n"
            "EOS_PY\n",
        ),
        (
            "python with the connection as a context manager",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "with c:\n"
            "    c.execute(\"INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa')\")\n"
            "    c.execute(\"INSERT INTO suppliers VALUES (2, 'Blue Ink', 'Eilat')\")\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in alts:
        _alternative(machine, "05-insert-suppliers", code, why)


# ---------------------------------------------------------------- docker: 06 update one price


def _update(stmt: str) -> str:
    return _sqlite(stmt)


@pytest.mark.docker
def test_06_the_solution_sets_the_price_of_the_stapler(machine):
    _setup(machine, "06-update-price")
    _solve(machine, "06-update-price")
    prices = _prices(machine)
    assert prices["stapler"] == 21.0
    assert len(prices) == 10


@pytest.mark.docker
def test_06_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("a wrong price", _update("UPDATE products SET price = 12 WHERE name = 'stapler';")),
        ("the old price kept", _update("UPDATE products SET price = 18.5 WHERE name = 'stapler';")),
        ("another product updated", _update("UPDATE products SET price = 21 WHERE name = 'notebook';")),
        ("the price as text", _update("UPDATE products SET price = 'twenty-one' WHERE name = 'stapler';")),
        ("the price with a unit", _update("UPDATE products SET price = '21 USD' WHERE name = 'stapler';")),
        ("the stapler deleted", _update("DELETE FROM products WHERE name = 'stapler';")),
        ("nothing done", "true"),
        ("the price off by a cent", _update("UPDATE products SET price = 21.01 WHERE name = 'stapler';")),
    ]
    for why, code in attempts:
        _near_miss(machine, "06-update-price", code, why)


@pytest.mark.docker
def test_06_equally_correct_alternatives_pass(machine):
    alts = [
        ("by name", _update("UPDATE products SET price = 21 WHERE name = 'stapler';")),
        ("by id", _update("UPDATE products SET price = 21.0 WHERE id = 3;")),
        ("lower case SQL", _update("update products set price=21 where name='stapler';")),
        ("an expression", _update("UPDATE products SET price = price + 2.5 WHERE name = 'stapler';")),
        ("double quotes", _update("UPDATE products SET price = 21 WHERE name = \\\"stapler\\\";")),
        ("a script from a file", "printf \"UPDATE products SET price = 21 WHERE name = 'stapler';\\n\" > ~/up.sql && sqlite3 ~/shop.db < ~/up.sql"),
        (
            "python's sqlite3 module",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.execute('UPDATE products SET price = ? WHERE name = ?', (21.0, 'stapler'))\n"
            "c.commit()\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in alts:
        _alternative(machine, "06-update-price", code, why)


# ---------------------------------------------------------------- docker: 08 the trap, UPDATE without WHERE


@pytest.mark.docker
def test_08_the_solution_changes_only_the_mug(machine):
    _setup(machine, "08-update-trap")
    _solve(machine, "08-update-trap")
    prices = _prices(machine)
    assert prices["mug"] == 30.0
    assert {n: p for n, p in prices.items() if n != "mug"} == {n: p for _i, n, p in PRODUCTS if n != "mug"}


@pytest.mark.docker
def test_08_the_trap_update_without_where_passes_the_price_item_and_fails_the_others_with_a_hint_on_where(machine):
    _setup(machine, "08-update-trap")
    _try(machine, _update("UPDATE products SET price = 30;"))
    assert set(_prices(machine).values()) == {30.0}
    res, parsed = _assert_failing_with_hints(machine, "08-update-trap", "after an UPDATE without WHERE")
    assert parsed.items[1].passed, "the mug has the right price: item 1 passes"
    failing = [i for i, it in parsed.items.items() if not it.passed]
    assert failing and 1 not in failing
    assert re.search(r"\bWHERE\b", _hints(parsed), re.I), f"a hint must name WHERE:\n{res.stdout}"


@pytest.mark.docker
def test_08_other_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("a wrong price for the mug", _update("UPDATE products SET price = 3 WHERE name = 'mug';")),
        ("every price raised by 6 (the mug lands on 30)", _update("UPDATE products SET price = price + 6;")),
        ("several rows by a range", _update("UPDATE products SET price = 30 WHERE id <= 7;")),
        ("the cheap products as well", _update("UPDATE products SET price = 30 WHERE price < 50;")),
        ("the wrong product", _update("UPDATE products SET price = 30 WHERE name = 'lamp';")),
        ("the mug and its neighbour", _update("UPDATE products SET price = 30 WHERE name = 'mug' OR name = 'lamp';")),
        ("nothing done", "true"),
        ("the price as text", _update("UPDATE products SET price = 'thirty' WHERE name = 'mug';")),
    ]
    for why, code in attempts:
        _near_miss(machine, "08-update-trap", code, why)


@pytest.mark.docker
def test_08_equally_correct_alternatives_pass(machine):
    alts = [
        ("by name", _update("UPDATE products SET price = 30 WHERE name = 'mug';")),
        ("by id", _update("UPDATE products SET price = 30.0 WHERE id = 7;")),
        ("lower case SQL", _update("update products set price=30 where name='mug';")),
        ("an expression", _update("UPDATE products SET price = price + 6 WHERE name = 'mug';")),
        ("every price raised, then the others put back by hand", (
            _update("UPDATE products SET price = 30;") + "\n"
            + "\n".join(_update(f"UPDATE products SET price = {p} WHERE id = {i};") for i, n, p in PRODUCTS if n != "mug")
        )),
        (
            "python's sqlite3 module",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.execute(\"UPDATE products SET price = 30 WHERE name = 'mug'\")\n"
            "c.commit()\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in alts:
        _alternative(machine, "08-update-trap", code, why)
