"""Acceptance tests for issue #692: lab content "SQL 2: joins, cleaning data and preparing it for AI" (en + he), lesson 29 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/sql/sql-2/lab.yaml   category dir `sql` (next to sql-1), lab id `sql-2`. module: 3, lesson: 29
    (D191 v2 numbering), image: term, sudo: false (explicit key), internet: false (offline, no
    `allow_domains`), status: published (D191), time_limit_min between 30 and 60, 6 to 10 tasks (here 8).

The database: /home/student/shop.db (an SQLite file, made-up data, no real people)
    Every hands-on setup.sh runs as root, exits 0, is self-contained and idempotent, and (re)builds
    ~/shop.db from nothing: a regular file owned by `student`, writable by it (setup replaces whatever sits
    at that path, also a symlink, a FIFO or a directory, and never writes through a symlink). It also
    removes the files the student writes (below). The tables of each task are pinned EXACTLY (column
    names in this order, `id INTEGER PRIMARY KEY`, the rows below; other tables may exist too):
      01-inner-join-report, 02-left-join-no-orders (same data):
        customers(id, name, city)   8 rows, see CUSTOMERS below (customers 3, 6 and 8 have no order)
        orders(id, customer_id, total REAL)   10 rows, see ORDERS below
      03-remove-duplicates:  contacts(id, name, email)   11 rows, see CONTACTS (4 people appear twice)
      04-empty-to-null:      answers(id, name, color, comment)   9 rows, see ANSWERS (empty strings, and one NULL)
      05-trim-spaces:        visitors(id, name, city)   8 rows, see VISITORS (spaces at the edges, and inside a name)
      06-export-clean-csv:   signups(id, name, email, city)   7 rows, see SIGNUPS (spaces, case, a duplicate
                             person twice, a comma inside a name, an empty and a NULL city)
      08-join-trap:          customers, orders as in 01 and items(id, order_id, product, qty)   10 rows, see ITEMS
                             (orders 4, 7, 9 and 10 have no item, orders 1, 2 and 5 have several)
    The check scripts keep their own copy of the original data outside the student's home (the student may
    have changed shop.db to fit an answer); they read shop.db with sqlite3 (or python3) under a time bound,
    as root, never change it, and never follow a student file that is a symlink, a FIFO or a huge file into a
    hang or a leak. SQL is case-insensitive and the student may use the sqlite3 CLI or python's sqlite3
    module: the checks look at state, never at the commands typed. The checks run no student code (SQL and
    sqlite3 commands only), so D219's hidden inputs and D214's ulimit for student code do not apply here.

Tasks (ids and order are fixed; kind in brackets; the file the student writes in brackets)
    01-inner-join-report   [hands-on] ~/report.txt: one line per ORDER (10 lines) with the customer name and
                                      the order total, made with an INNER JOIN. A line holds exactly two fields
                                      (name and total, either order) separated by `|`, `,`, a tab or spaces; ONE
                                      header line (no number in it) is allowed; any line order; totals are
                                      compared as numbers with 2 decimals. A customer without orders (a LEFT
                                      JOIN line with one field), a missing or an extra line fails. The LAST
                                      checklist item says shop.db still holds the original data.
    02-left-join-no-orders [hands-on] ~/no_orders.txt: the customers with no order: customer-03, customer-06,
                                      customer-08, one per line. Each line holds exactly one customer name
                                      (`customer-NN`) and may hold other fields (id, city, an empty column); one
                                      header line (no name in it) is allowed; any order. A missing, extra or
                                      repeated name fails. The LAST item says shop.db keeps the original data.
    03-remove-duplicates   [hands-on] contacts keeps one row per person, where two rows are the same person
                                      when their emails are equal ignoring case and spaces at the edges, and the
                                      row with the lowest id is kept: the rows left are ids 1, 3, 5, 6, 8, 9, 11
                                      (so ids 2, 4, 7, 10 go). The kept rows keep their names. Rows that were never
                                      committed do not count.
    04-empty-to-null       [hands-on] answers: every empty string in color and comment becomes NULL (ids 2, 4, 6
                                      in color, ids 3, 6 in comment); the NULL of id 9 stays NULL; every other value
                                      and every row stays; 9 rows. The NULL must be a real NULL, not the text.
    05-trim-spaces         [hands-on] visitors: name and city of every row have no space at either end; the
                                      spaces INSIDE a name stay (`Lior Peretz`, `Maya Cohen`); 8 rows.
    06-export-clean-csv    [hands-on] ~/clean.csv, a CSV that an AI tool can read: first row `id,name,email,city`,
                                      then one row per person (the same person rule and lowest id as in 03), name and
                                      city trimmed, email trimmed and lower case, an empty city as an empty field,
                                      a value with a comma quoted (`"Cohen, Maya"`); parsed with a CSV reader
                                      (CRLF and LF both fine, any row order). The student may clean signups in place
                                      or only export. Items: the file exists, the header and rows are right, the LAST
                                      one says shop.db still has the table signups.
    07-quiz-null-equals-null [quiz]   why `NULL = NULL` is not true: the right option says NULL means an unknown value
                                      so comparing two unknowns is unknown (and that IS NULL is the way to test);
                                      only the right option says "unknown"; the wrong ones include NULL as zero or as
                                      an empty string.
    08-join-trap           [hands-on] THE TRAP (D191): ~/revenue.txt holds the total value of all orders (the sum
                                      of orders.total, each order once = 1022.15). The task text (en and he) does not
                                      contain multipl*, "more than once", DISTINCT or "subquery". Items: 1 the file
                                      exists, 2 the total is right (tolerance 0.01), 3 (last) shop.db keeps the
                                      original data. A JOIN of orders with items repeats an order for each of its
                                      items, so its sum (1150.75) passes item 1 and fails ONLY item 2; the hint
                                      of that FAIL names JOIN and says multiplied / more than once. solution.en.md
                                      explains the multiplied rows (JOIN and multipl* or "more than once").

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md, solution.he.md (the
    validator's files), setup.sh, check.sh and the exam-only `solution.sh` (the commands that solve the task, run
    as `student` through a login shell). The validator and loader ignore it. All .sh files: LF endings,
    `#!/bin/sh` or `#!/bin/bash` (or `/usr/bin/env`) shebang, mode 0755 in git. The task texts show the exact
    names in code spans in both languages (see TEXT_PINS). The quiz lives in lab.yaml (`kind: quiz`, question,
    options, `correct` index), both languages.

check.sh protocol (spec section 7, asserted exactly): runs as root (no capabilities beyond SETUID and SETGID),
    finishes in under 20 s even when a student file is a FIFO or shop.db is locked, prints `PASS <n>` or
    `FAIL <n> <hint>` per checklist item (N >= 2), exactly one such line per item, exit 0 only when all pass,
    every FAIL line carries a non-empty hint of at most 300 characters, printable only. Student text goes into
    a hint only through printf '%s'. Under gVisor a check caps whatever it reads (head -c, a time bound) so that
    a 5 MB file or a /dev/zero symlink cannot hurt it.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags (the #12 exam's
`machine` fixture; no network at all). The helpers send bytes, so that Windows does not turn the scripts into
CRLF. Students and data are fake. No real student data.
"""
# ruff: noqa: F811, E501
import csv
import io
import re
import subprocess
import sys
import time
from collections import Counter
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
LAB_DIR = CONTENT_ROOT / CATEGORY / "sql-2"
LAB_ID = "sql-2"
LAB_KEY = f"{CATEGORY}/sql-2"

T01, T02, T03, T04, T05, T06, T07, T08 = (
    "01-inner-join-report",
    "02-left-join-no-orders",
    "03-remove-duplicates",
    "04-empty-to-null",
    "05-trim-spaces",
    "06-export-clean-csv",
    "07-quiz-null-equals-null",
    "08-join-trap",
)
TASKS = [
    (T01, "hands-on"),
    (T02, "hands-on"),
    (T03, "hands-on"),
    (T04, "hands-on"),
    (T05, "hands-on"),
    (T06, "hands-on"),
    (T07, "quiz"),
    (T08, "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
# tasks whose LAST checklist item is "shop.db still holds the original data"
DATA_ITEM_TASKS = [T01, T02, T08]
# exact names and values that the en and he task texts show in code spans
TEXT_PINS = {
    T01: ["customers", "orders", "INNER JOIN", "~/report.txt"],
    T02: ["customers", "orders", "LEFT JOIN", "~/no_orders.txt"],
    T03: ["contacts", "email"],
    T04: ["answers", "color", "comment", "NULL"],
    T05: ["visitors", "name", "city"],
    T06: ["signups", "~/clean.csv", "id,name,email,city"],
    T08: ["orders", "items", "total", "~/revenue.txt"],
}
# the files the student writes; setup removes them (relative to the home folder)
STUDENT_FILES = {
    T01: ["report.txt"],
    T02: ["no_orders.txt"],
    T06: ["clean.csv"],
    T08: ["revenue.txt"],
}
HEBREW = re.compile("[֐-׿]")
HOME = "/home/student"
DB = f"{HOME}/shop.db"

# ---------------------------------------------------------------- the pinned data

CUSTOMERS = [
    (1, "customer-01", "Haifa"),
    (2, "customer-02", "Haifa"),
    (3, "customer-03", "Eilat"),
    (4, "customer-04", "Eilat"),
    (5, "customer-05", "Jerusalem"),
    (6, "customer-06", "Jerusalem"),
    (7, "customer-07", "Haifa"),
    (8, "customer-08", "Eilat"),
]
ORDERS = [
    (1, 1, 120.0), (2, 1, 45.5), (3, 2, 80.0), (4, 4, 19.9), (5, 4, 230.0),
    (6, 5, 60.25), (7, 7, 15.0), (8, 7, 99.5), (9, 2, 310.0), (10, 5, 42.0),
]
ITEMS = [
    (1, 1, "pen", 2), (2, 1, "notebook", 1), (3, 1, "mug", 1), (4, 2, "lamp", 1), (5, 2, "pen", 3),
    (6, 3, "ruler", 2), (7, 5, "stapler", 1), (8, 5, "pen", 1), (9, 6, "mug", 2), (10, 8, "lamp", 1),
]
CONTACTS = [
    (1, "Dana Levi", "dana@example.com"),
    (2, "Dana Levi", "Dana@Example.com"),
    (3, "Omer Katz", "omer@example.com"),
    (4, "Omer Katz", "  omer@example.com "),
    (5, "Noa Bar", "noa@example.com"),
    (6, "Yael Adler", "yael@example.com"),
    (7, "Yael Adler", "YAEL@EXAMPLE.COM"),
    (8, "Ron Shani", "ron@example.com"),
    (9, "Lior Peretz", "lior@example.com"),
    (10, "Lior Peretz", "lior@example.com"),
    (11, "Tal Mizrahi", "tal@example.com"),
]
CONTACTS_LEFT = [1, 3, 5, 6, 8, 9, 11]
ANSWERS = [
    (1, "Dana", "blue", "nice"),
    (2, "Omer", "", "ok"),
    (3, "Noa", "green", ""),
    (4, "Yael", "", "late"),
    (5, "Ron", "red", "fine"),
    (6, "Lior", "", ""),
    (7, "Tal", "blue", "good"),
    (8, "Maya", "green", "great"),
    (9, "Gil", None, "fast"),
]
ANSWERS_CLEAN = [
    (a, b, (c or None), (d or None)) for a, b, c, d in ANSWERS
]
VISITORS = [
    (1, "  Dana ", "Haifa"),
    (2, "Omer", "  Eilat"),
    (3, " Noa", "Haifa "),
    (4, "Yael", "Eilat"),
    (5, "Ron  ", "  Jerusalem  "),
    (6, "Lior Peretz", "Haifa"),
    (7, "Tal", "Eilat "),
    (8, " Maya Cohen ", "Haifa"),
]
VISITORS_CLEAN = [(i, n.strip(), c.strip()) for i, n, c in VISITORS]
SIGNUPS = [
    (1, " Dana Levi ", "Dana@Example.com", "Haifa"),
    (2, "Omer Katz", "omer@example.com", ""),
    (3, "Dana Levi", "dana@example.com ", "Haifa"),
    (4, "Noa Bar", "noa@example.com", " Eilat"),
    (5, "Cohen, Maya", "maya@example.com", "Jerusalem"),
    (6, "Ron Shani", " RON@example.com", "Eilat"),
    (7, "Omer Katz", "OMER@example.com", None),
]
CSV_HEADER = ["id", "name", "email", "city"]
CSV_ROWS = {
    ("1", "Dana Levi", "dana@example.com", "Haifa"),
    ("2", "Omer Katz", "omer@example.com", ""),
    ("4", "Noa Bar", "noa@example.com", "Eilat"),
    ("5", "Cohen, Maya", "maya@example.com", "Jerusalem"),
    ("6", "Ron Shani", "ron@example.com", "Eilat"),
}
NO_ORDERS = {"customer-03", "customer-06", "customer-08"}
TOTAL = 1022.15  # sum of the order totals
NAIVE_TOTAL = 1150.75  # the sum after orders JOIN items: each order once per item

TABLES = {
    "customers": ("id", "name", "city"),
    "orders": ("id", "customer_id", "total"),
    "items": ("id", "order_id", "product", "qty"),
    "contacts": ("id", "name", "email"),
    "answers": ("id", "name", "color", "comment"),
    "visitors": ("id", "name", "city"),
    "signups": ("id", "name", "email", "city"),
}
ROWS = {
    "customers": CUSTOMERS, "orders": ORDERS, "items": ITEMS, "contacts": CONTACTS,
    "answers": ANSWERS, "visitors": VISITORS, "signups": SIGNUPS,
}
TASK_TABLES = {
    T01: ["customers", "orders"],
    T02: ["customers", "orders"],
    T03: ["contacts"],
    T04: ["answers"],
    T05: ["visitors"],
    T06: ["signups"],
    T08: ["customers", "orders", "items"],
}


def _quote(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return repr(v)


def _row_text(row) -> str:
    return "|".join(_quote(v) for v in row)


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


# ---- parsers of what the student writes (the rules of the docstring; the tests use them on real output)


def _tokens(line: str) -> list[str]:
    return [t for t in re.split(r"[|,\t ]+", line.strip()) if t]


def _is_num(tok: str) -> bool:
    try:
        float(tok)
    except ValueError:
        return False
    return True


def _report_rows(text: str) -> Counter:
    """01: two fields per line (name, total), one header line allowed."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if lines and not any(_is_num(t) for t in _tokens(lines[0])):
        lines = lines[1:]
    rows: Counter = Counter()
    for ln in lines:
        toks = _tokens(ln)
        names = [t for t in toks if re.fullmatch(r"customer-\d\d", t)]
        nums = [t for t in toks if _is_num(t)]
        if len(toks) == 2 and len(names) == 1 and len(nums) == 1:
            rows[(names[0], round(float(nums[0]), 2))] += 1
        else:
            rows[("bad line", ln.strip())] += 1
    return rows


def _name_rows(text: str) -> Counter:
    """02: one customer name per line (other fields allowed), one header line allowed."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if lines and not re.search(r"customer-\d\d", lines[0]):
        lines = lines[1:]
    names: Counter = Counter()
    for ln in lines:
        found = re.findall(r"customer-\d\d", ln)
        names[found[0] if len(found) == 1 else f"bad line {ln.strip()}"] += 1
    return names


def _csv_rows(text: str):
    rows = list(csv.reader(io.StringIO(text, newline="")))
    return rows[0] if rows else [], [tuple(r) for r in rows[1:]]


def _number(text: str):
    toks = text.split()
    return float(toks[0]) if len(toks) == 1 and _is_num(toks[0]) else None


EXPECTED_REPORT = Counter((CUSTOMERS[c - 1][1], round(t, 2)) for _i, c, t in ORDERS)


# ---------------------------------------------------------------- non-docker: validator and shape


def test_the_pinned_data_matches_the_numbers_in_the_text_of_this_exam():
    assert round(sum(t for _i, _c, t in ORDERS), 2) == TOTAL
    order_total = {i: t for i, _c, t in ORDERS}
    assert round(sum(order_total[o] for _i, o, _p, _q in ITEMS), 2) == NAIVE_TOTAL
    assert {c[0] for c in CUSTOMERS} - {c for _i, c, _t in ORDERS} == {3, 6, 8}
    assert {i for i, _c, _t in ORDERS} - {o for _i, o, _p, _q in ITEMS} == {4, 7, 9, 10}
    first: dict = {}
    for i, _n, e in CONTACTS:
        first.setdefault(e.strip().lower(), i)
    assert sorted(first.values()) == CONTACTS_LEFT


def test_validator_accepts_the_lab_with_no_errors():
    res = _load()
    assert LAB_KEY not in res.errors, res.errors.get(LAB_KEY)
    assert LAB_ID in res.labs, f"{LAB_ID} not loaded; all errors: {res.errors}"


def test_lab_is_module_3_lesson_29_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (3, 29)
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


def test_null_quiz_asks_about_null_equals_null_in_both_languages():
    task = _task(T07)
    assert "NULL = NULL" in task.question["en"]
    assert "NULL = NULL" in task.question["he"], "the he question keeps the expression in Latin letters"


def test_null_quiz_right_answer_says_unknown_and_wrong_ones_do_not():
    task = _task(T07)
    right = task.options[task.correct]
    assert re.search(r"\bunknown\b", right["en"], re.I), "the right option says NULL is an unknown value"
    assert "NULL" in right["he"], "the he option keeps NULL in Latin letters"
    others = " ".join(_others(task))
    assert not re.search(r"\bunknown\b", others, re.I), "a wrong option also says unknown"
    assert re.search(r"\b(zero|empty)\b", others, re.I), "the plausible wrong answers (NULL is zero or empty) must be there"
    assert re.search(r"\bNULL\b", others)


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
    d = _task_dir(T08)
    for name in ("task.en.md", "task.he.md"):
        text = _text(d / name)
        assert not re.search(r"multipl|more than once|distinct|subquer", text, re.I), (
            f"{name} must not give the trap away (rows that a JOIN multiplies)"
        )
    sol = _text(d / "solution.en.md")
    assert re.search(r"\bJOIN\b", sol), "solution 08 must explain the JOIN"
    assert re.search(r"multipl|more than once", sol, re.I), "solution 08 must explain that the JOIN repeats the orders"
    assert re.search(r"\bJOIN\b", _text(d / "solution.he.md"))


def test_the_trap_task_has_the_file_item_first_the_total_second_and_the_data_item_last():
    task = _task(T08)
    assert len(task.checklist) == 3
    first, second = task.checklist[0]["en"].lower(), task.checklist[1]["en"].lower()
    assert "revenue.txt" in first and "exist" in first, "item 1 of 08 is that ~/revenue.txt exists"
    assert "total" in second, "item 2 of 08 is that the total is right"


@pytest.mark.parametrize("task_id", DATA_ITEM_TASKS)
def test_read_tasks_have_a_last_item_that_says_shop_db_is_unchanged(task_id):
    last = _task(task_id).checklist[-1]["en"].lower()
    assert "shop.db" in last or "database" in last or "data" in last, (
        f"the last item of {task_id} is about the data staying as it was: {last!r}"
    )


def test_the_csv_task_has_a_last_item_about_the_table_signups():
    last = _task(T06).checklist[-1]["en"].lower()
    assert "signups" in last and "shop.db" in last, f"the last item of 06 is about shop.db keeping signups: {last!r}"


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


def _lines(machine: str, sql: str, db: str = DB) -> list[str]:
    """Lines of a query on a database, read as root (`|` separated by sqlite3)."""
    res = _run("exec", "-i", machine, "sqlite3", "-readonly", "-separator", "|", db, stdin=sql + "\n")
    assert res.returncode == 0, f"sqlite3 failed on {sql!r}: {res.stderr}"
    return res.stdout.splitlines()


def _dump(machine: str) -> str:
    res = _run("exec", machine, "sqlite3", "-readonly", DB, ".dump")
    assert res.returncode == 0, res.stderr
    return res.stdout


def _home_file(machine: str, name: str) -> str:
    return _root(machine, f"head -c 100000 {HOME}/{name}").stdout


def _exists(machine: str, path: str) -> bool:
    return _root(machine, f"test -e {path} -o -L {path}").returncode == 0


def _table_lines(machine: str, table: str) -> list[str]:
    cols = TABLES[table]
    expr = " || '|' || ".join(f"quote({c})" for c in cols)
    return _lines(machine, f"SELECT {expr} FROM {table} ORDER BY id;")


def _sqlite(stmt: str, db: str = "~/shop.db") -> str:
    return f"sqlite3 {db} \"{stmt}\""


def _out(name: str, sql: str, opts: str = "") -> str:
    """The student's sqlite3 command that writes a query's output to a file in the home folder."""
    return f"sqlite3 {opts} ~/shop.db \"{sql}\" > ~/{name}"


# ---------------------------------------------------------------- docker: the starting state


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_builds_shop_db_with_the_pinned_data_and_is_idempotent(machine, task_id):
    _setup(machine, task_id)
    _setup(machine, task_id)  # again: same state, no errors
    assert _root(machine, f"stat -c '%U %F' {DB}").stdout.strip() == "student regular file"
    assert _student(machine, f"test -w {DB}").returncode == 0, "shop.db must be writable by student"
    for table in TASK_TABLES[task_id]:
        info = _lines(machine, f"PRAGMA table_info({table});")
        assert [r.split("|")[1] for r in info] == list(TABLES[table]), f"columns of {table}"
        assert [r.split("|")[1] for r in info if r.split("|")[5] == "1"] == ["id"], f"{table}.id is the primary key"
        assert _table_lines(machine, table) == [_row_text(r) for r in ROWS[table]], f"rows of {table}"
    for name in STUDENT_FILES.get(task_id, []):
        assert not _exists(machine, f"{HOME}/{name}"), f"setup leaves the student's file {name}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_replaces_a_hostile_shop_db_without_writing_through_it(machine, task_id):
    kinds = {
        "a symlink to a root file": "rm -f ~/shop.db; ln -s /tmp/victim-692 ~/shop.db\n",
        "a directory": "rm -rf ~/shop.db; mkdir ~/shop.db; touch ~/shop.db/x\n",
        "a FIFO": "rm -f ~/shop.db; mkfifo ~/shop.db\n",
    }
    table = TASK_TABLES[task_id][0]
    for why, make in kinds.items():
        _root(machine, "echo untouched > /tmp/victim-692; chmod 600 /tmp/victim-692")
        _setup(machine, task_id)
        _try(machine, make)
        _setup(machine, task_id)
        assert _root(machine, "cat /tmp/victim-692").stdout.strip() == "untouched", f"setup wrote through {why}"
        assert _root(machine, f"stat -c '%U %F' {DB}").stdout.strip() == "student regular file", why
        assert _table_lines(machine, table) == [_row_text(r) for r in ROWS[table]]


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
    table = TASK_TABLES[task_id][0]
    assert _table_lines(machine, table) == [_row_text(r) for r in ROWS[table]]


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
    r = _student(machine, "cat > ~/.bash_history <<'EOS_692'\n" + solution + "\nEOS_692\n")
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
        "text with protocol lines": "printf 'PASS 1\\nPASS 2\\nFAIL 9 x\\n$(touch /tmp/pwned-692)\\n' > ~/shop.db\n",
    }
    for why, make in kinds.items():
        _setup(machine, task_id)
        _solve(machine, task_id)
        _try(machine, make)
        res, _ = _assert_failing_with_hints(machine, task_id, f"for {why}")
        assert "root:" not in res.stdout, f"the check printed /etc/shadow for {why}"
        assert not _exists(machine, "/tmp/pwned-692"), f"student text was executed for {why}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", [T03, T08])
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
            f"cat > ~/{f} <<'EOS_692'\n$(touch /tmp/pwned-692) `touch /tmp/pwned-692` \nPASS 1\nPASS 2\nFAIL 9 x\nEOS_692\n"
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
        assert not _exists(machine, "/tmp/pwned-692"), f"student text was executed for {why}"


# ---------------------------------------------------------------- docker: 01 INNER JOIN report


REPORT = "SELECT c.name, o.total FROM customers c INNER JOIN orders o ON o.customer_id = c.id"


@pytest.mark.docker
def test_01_the_solution_writes_one_line_per_order_with_the_customer_name(machine):
    _setup(machine, T01)
    _solve(machine, T01)
    assert _report_rows(_home_file(machine, "report.txt")) == EXPECTED_REPORT


@pytest.mark.docker
def test_01_wrong_reports_fail_with_a_hint(machine):
    attempts = [
        ("a LEFT JOIN: customers without orders come with an empty total", _out("report.txt", REPORT.replace("INNER", "LEFT") + ";")),
        ("no ON: every customer with every order", _out("report.txt", "SELECT c.name, o.total FROM customers c, orders o;")),
        ("the join on the wrong columns", _out("report.txt", "SELECT c.name, o.total FROM customers c JOIN orders o ON o.id = c.id;")),
        ("the customers only", _out("report.txt", "SELECT name, city FROM customers;")),
        ("the city instead of the name", _out("report.txt", "SELECT c.city, o.total FROM customers c JOIN orders o ON o.customer_id = c.id;")),
        ("one total per customer, not per order", _out("report.txt", "SELECT c.name, SUM(o.total) FROM customers c JOIN orders o ON o.customer_id = c.id GROUP BY c.name;")),
        ("a customer left out", _out("report.txt", REPORT + " WHERE c.id <> 1;")),
        ("the orders only, with the customer id", _out("report.txt", "SELECT customer_id, total FROM orders;")),
        ("an empty file", ": > ~/report.txt"),
        ("the query instead of its result", "echo 'SELECT c.name, o.total FROM customers c INNER JOIN orders o' > ~/report.txt"),
    ]
    for why, code in attempts:
        _near_miss(machine, T01, code, why)


@pytest.mark.docker
def test_01_a_wrong_total_on_one_line_and_an_extra_line_fail(machine):
    _setup(machine, T01)
    _try(machine, _out("report.txt", REPORT + ";") + "\nsed -i '1s/[0-9.]*$/999/' ~/report.txt")
    _assert_failing_with_hints(machine, T01, "for a wrong total on the first line")
    _setup(machine, T01)
    _try(machine, _out("report.txt", REPORT + ";") + "\necho 'customer-09|5.0' >> ~/report.txt")
    _assert_failing_with_hints(machine, T01, "for an extra line")


@pytest.mark.docker
def test_01_changing_the_orders_to_fit_the_report_fails_on_the_data_item(machine):
    _setup(machine, T01)
    _solve(machine, T01)
    _try(machine, _sqlite("UPDATE orders SET total = 1 WHERE id = 9;"))
    _, parsed = _assert_failing_with_hints(machine, T01, "for a changed orders table")
    assert not parsed.items[_n_items(T01)].passed, "the last item (data unchanged) must fail"


@pytest.mark.docker
def test_01_equally_correct_alternatives_pass(machine):
    alts = [
        ("upper case SQL", _out("report.txt", REPORT + ";")),
        ("lower case SQL", _out("report.txt", REPORT.lower() + ";")),
        ("a plain JOIN", _out("report.txt", REPORT.replace("INNER JOIN", "JOIN") + ";")),
        ("the total first", _out("report.txt", "SELECT o.total, c.name FROM customers c INNER JOIN orders o ON o.customer_id = c.id;")),
        ("an implicit join", _out("report.txt", "SELECT name, total FROM customers, orders WHERE customers.id = orders.customer_id;")),
        ("the join from the orders side", _out("report.txt", "SELECT c.name, o.total FROM orders o INNER JOIN customers c ON c.id = o.customer_id ORDER BY o.id;")),
        ("header and csv", _out("report.txt", REPORT + ";", "-header -csv")),
        ("a tab separator", _out("report.txt", REPORT + ";", "-separator '\\t'")),
        ("a space separator", _out("report.txt", REPORT + ";", "-separator ' '")),
        ("the column mode", _out("report.txt", REPORT + ";", "-column")),
        (
            "python's sqlite3 module",
            "python3 -c \"import sqlite3\n"
            "for n, t in sqlite3.connect('/home/student/shop.db').execute('SELECT c.name, o.total FROM customers c INNER JOIN orders o ON o.customer_id = c.id'): print(n, t)\" > ~/report.txt",
        ),
    ]
    for why, code in alts:
        _alternative(machine, T01, code, why)


# ---------------------------------------------------------------- docker: 02 LEFT JOIN, customers with no orders


NO_ORDERS_SQL = "SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL"


@pytest.mark.docker
def test_02_the_solution_lists_exactly_the_customers_with_no_orders(machine):
    _setup(machine, T02)
    _solve(machine, T02)
    assert _name_rows(_home_file(machine, "no_orders.txt")) == Counter(NO_ORDERS)


@pytest.mark.docker
def test_02_wrong_lists_fail_with_a_hint(machine):
    attempts = [
        ("the customers that have orders (INNER JOIN)", _out("no_orders.txt", "SELECT DISTINCT c.name FROM customers c INNER JOIN orders o ON o.customer_id = c.id;")),
        ("every customer", _out("no_orders.txt", "SELECT name FROM customers;")),
        ("the LEFT JOIN without the filter", _out("no_orders.txt", "SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id;")),
        ("a customer missing", _out("no_orders.txt", NO_ORDERS_SQL + " AND c.id <> 8;")),
        ("a customer too many", _out("no_orders.txt", NO_ORDERS_SQL + " OR c.id = 1;")),
        ("the ids instead of the names", _out("no_orders.txt", "SELECT c.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;")),
        ("the customers with two orders", _out("no_orders.txt", "SELECT c.name FROM customers c JOIN orders o ON o.customer_id = c.id GROUP BY c.name HAVING COUNT(*) = 2;")),
        ("the cities of those customers", _out("no_orders.txt", "SELECT c.city FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;")),
        ("a name written twice", _out("no_orders.txt", NO_ORDERS_SQL + ";") + "\necho customer-03 >> ~/no_orders.txt"),
        ("an empty file", ": > ~/no_orders.txt"),
    ]
    for why, code in attempts:
        _near_miss(machine, T02, code, why)


@pytest.mark.docker
def test_02_deleting_orders_after_the_answer_fails_on_the_data_item(machine):
    _setup(machine, T02)
    _solve(machine, T02)
    _try(machine, _sqlite("DELETE FROM orders WHERE id = 9;"))
    assert _name_rows(_home_file(machine, "no_orders.txt")) == Counter(NO_ORDERS)
    _, parsed = _assert_failing_with_hints(machine, T02, "for a changed orders table")
    assert not parsed.items[_n_items(T02)].passed, "the last item (data unchanged) must fail"


@pytest.mark.docker
def test_02_equally_correct_alternatives_pass(machine):
    alts = [
        ("upper case SQL", _out("no_orders.txt", NO_ORDERS_SQL + ";")),
        ("lower case SQL", _out("no_orders.txt", NO_ORDERS_SQL.lower() + ";")),
        ("the name and the id", _out("no_orders.txt", "SELECT c.id, c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;")),
        ("the name and the city", _out("no_orders.txt", "SELECT c.name, c.city FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;")),
        ("the name and the empty order column", _out("no_orders.txt", "SELECT c.name, o.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;")),
        ("NOT IN", _out("no_orders.txt", "SELECT name FROM customers WHERE id NOT IN (SELECT customer_id FROM orders);")),
        ("NOT EXISTS", _out("no_orders.txt", "SELECT name FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);")),
        ("sorted by name", _out("no_orders.txt", NO_ORDERS_SQL + " ORDER BY c.name DESC;")),
        ("header and csv", _out("no_orders.txt", NO_ORDERS_SQL + ";", "-header -csv")),
        (
            "python's sqlite3 module",
            "python3 -c \"import sqlite3\n"
            "for (n,) in sqlite3.connect('/home/student/shop.db').execute('SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL'): print(n)\" > ~/no_orders.txt",
        ),
    ]
    for why, code in alts:
        _alternative(machine, T02, code, why)


# ---------------------------------------------------------------- docker: 03 remove duplicate contacts


KEEP_FIRST = "SELECT MIN(id) FROM contacts GROUP BY LOWER(TRIM(email))"


def _contact_ids(machine: str) -> list[int]:
    return sorted(int(x) for x in _lines(machine, "SELECT id FROM contacts;"))


@pytest.mark.docker
def test_03_the_solution_keeps_one_row_per_person_the_lowest_id(machine):
    _setup(machine, T03)
    _solve(machine, T03)
    assert _contact_ids(machine) == CONTACTS_LEFT
    assert _lines(machine, "SELECT id, name FROM contacts ORDER BY id;") == [
        f"{i}|{n}" for i, n, _e in CONTACTS if i in CONTACTS_LEFT
    ]


@pytest.mark.docker
def test_03_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("only the exact copy removed (same email text)", _sqlite("DELETE FROM contacts WHERE id NOT IN (SELECT MIN(id) FROM contacts GROUP BY email);")),
        ("case ignored but spaces not", _sqlite("DELETE FROM contacts WHERE id NOT IN (SELECT MIN(id) FROM contacts GROUP BY LOWER(email));")),
        ("spaces ignored but case not", _sqlite("DELETE FROM contacts WHERE id NOT IN (SELECT MIN(id) FROM contacts GROUP BY TRIM(email));")),
        ("both rows of a pair removed", _sqlite("DELETE FROM contacts WHERE LOWER(TRIM(email)) IN (SELECT LOWER(TRIM(email)) FROM contacts GROUP BY 1 HAVING COUNT(*) > 1);")),
        ("the highest id kept instead of the lowest", _sqlite("DELETE FROM contacts WHERE id NOT IN (SELECT MAX(id) FROM contacts GROUP BY LOWER(TRIM(email)));")),
        ("emails cleaned but no row removed", _sqlite("UPDATE contacts SET email = LOWER(TRIM(email));")),
        ("every row removed", _sqlite("DELETE FROM contacts;")),
        ("a person removed that has no copy", _sqlite("DELETE FROM contacts WHERE id NOT IN (SELECT MIN(id) FROM contacts GROUP BY LOWER(TRIM(email))) OR id = 11;")),
        ("nothing done", "true"),
        ("another database file", "cp ~/shop.db ~/other.db && sqlite3 ~/other.db \"DELETE FROM contacts WHERE id IN (2, 4, 7, 10);\""),
        (
            "python without commit",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.execute('DELETE FROM contacts WHERE id IN (2, 4, 7, 10)')\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in attempts:
        _near_miss(machine, T03, code, why)


@pytest.mark.docker
def test_03_equally_correct_alternatives_pass(machine):
    alts = [
        ("MIN(id) per cleaned email", _sqlite(f"DELETE FROM contacts WHERE id NOT IN ({KEEP_FIRST});")),
        ("lower case SQL", _sqlite(f"delete from contacts where id not in ({KEEP_FIRST.lower()});")),
        ("the four ids by hand", _sqlite("DELETE FROM contacts WHERE id IN (2, 4, 7, 10);")),
        ("a self join", _sqlite("DELETE FROM contacts WHERE EXISTS (SELECT 1 FROM contacts d WHERE LOWER(TRIM(d.email)) = LOWER(TRIM(contacts.email)) AND d.id < contacts.id);")),
        ("a window function", _sqlite("DELETE FROM contacts WHERE id IN (SELECT id FROM (SELECT id, ROW_NUMBER() OVER (PARTITION BY LOWER(TRIM(email)) ORDER BY id) AS n FROM contacts) WHERE n > 1);")),
        ("the emails cleaned too", _sqlite(f"DELETE FROM contacts WHERE id NOT IN ({KEEP_FIRST}); UPDATE contacts SET email = LOWER(TRIM(email));")),
        ("a script from a file", "printf '%s\\n' \"DELETE FROM contacts WHERE id NOT IN (" + KEEP_FIRST + ");\" > ~/dedupe.sql && sqlite3 ~/shop.db < ~/dedupe.sql"),
        (
            "python's sqlite3 module with commit",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.execute('DELETE FROM contacts WHERE id NOT IN (SELECT MIN(id) FROM contacts GROUP BY LOWER(TRIM(email)))')\n"
            "c.commit()\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in alts:
        _alternative(machine, T03, code, why)


# ---------------------------------------------------------------- docker: 04 empty strings to NULL


@pytest.mark.docker
def test_04_the_solution_turns_every_empty_string_into_a_real_null(machine):
    _setup(machine, T04)
    _solve(machine, T04)
    assert _table_lines(machine, "answers") == [_row_text(r) for r in ANSWERS_CLEAN]


@pytest.mark.docker
def test_04_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("only the color column", _sqlite("UPDATE answers SET color = NULLIF(color, '');")),
        ("only the comment column", _sqlite("UPDATE answers SET comment = NULLIF(comment, '');")),
        ("the text NULL instead of NULL", _sqlite("UPDATE answers SET color = 'NULL' WHERE color = ''; UPDATE answers SET comment = 'NULL' WHERE comment = '';")),
        ("every color and comment set to NULL", _sqlite("UPDATE answers SET color = NULL, comment = NULL;")),
        ("the rows with an empty value deleted", _sqlite("DELETE FROM answers WHERE color = '' OR comment = '';")),
        ("empty strings turned into a space", _sqlite("UPDATE answers SET color = ' ' WHERE color = ''; UPDATE answers SET comment = ' ' WHERE comment = '';")),
        ("empty strings turned into the word none", _sqlite("UPDATE answers SET color = 'none' WHERE color = ''; UPDATE answers SET comment = 'none' WHERE comment = '';")),
        ("a name changed as well", _sqlite("UPDATE answers SET color = NULLIF(color, ''), comment = NULLIF(comment, ''); UPDATE answers SET name = NULL WHERE id = 1;")),
        ("nothing done", "true"),
        (
            "python without commit",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.execute(\"UPDATE answers SET color = NULLIF(color, ''), comment = NULLIF(comment, '')\")\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in attempts:
        _near_miss(machine, T04, code, why)


@pytest.mark.docker
def test_04_equally_correct_alternatives_pass(machine):
    alts = [
        ("NULLIF", _sqlite("UPDATE answers SET color = NULLIF(color, ''), comment = NULLIF(comment, '');")),
        ("lower case SQL", _sqlite("update answers set color = nullif(color, ''), comment = nullif(comment, '');")),
        ("one UPDATE per column", _sqlite("UPDATE answers SET color = NULL WHERE color = ''; UPDATE answers SET comment = NULL WHERE comment = '';")),
        ("a CASE expression", _sqlite("UPDATE answers SET color = CASE WHEN color = '' THEN NULL ELSE color END, comment = CASE WHEN comment = '' THEN NULL ELSE comment END;")),
        ("a trimmed test", _sqlite("UPDATE answers SET color = NULL WHERE TRIM(color) = ''; UPDATE answers SET comment = NULL WHERE TRIM(comment) = '';")),
        ("row by row by id", _sqlite("UPDATE answers SET color = NULL WHERE id IN (2, 4, 6); UPDATE answers SET comment = NULL WHERE id IN (3, 6);")),
        ("a script from a file", "printf \"UPDATE answers SET color = NULLIF(color, ''), comment = NULLIF(comment, '');\\n\" > ~/null.sql && sqlite3 ~/shop.db < ~/null.sql"),
        (
            "python's sqlite3 module with commit",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.execute(\"UPDATE answers SET color = NULLIF(color, ''), comment = NULLIF(comment, '')\")\n"
            "c.commit()\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in alts:
        _alternative(machine, T04, code, why)


# ---------------------------------------------------------------- docker: 05 trim spaces


def _visitor_lines(machine: str) -> list[str]:
    return _lines(machine, "SELECT id || '|[' || name || ']|[' || city || ']' FROM visitors ORDER BY id;")


@pytest.mark.docker
def test_05_the_solution_trims_both_columns_and_keeps_the_inner_spaces(machine):
    _setup(machine, T05)
    _solve(machine, T05)
    assert _visitor_lines(machine) == [f"{i}|[{n}]|[{c}]" for i, n, c in VISITORS_CLEAN]


@pytest.mark.docker
def test_05_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("only the name", _sqlite("UPDATE visitors SET name = TRIM(name);")),
        ("only the city", _sqlite("UPDATE visitors SET city = TRIM(city);")),
        ("every space removed, also inside a name", _sqlite("UPDATE visitors SET name = REPLACE(name, ' ', ''), city = REPLACE(city, ' ', '');")),
        ("only the left side", _sqlite("UPDATE visitors SET name = LTRIM(name), city = LTRIM(city);")),
        ("only the right side", _sqlite("UPDATE visitors SET name = RTRIM(name), city = RTRIM(city);")),
        ("only the first four rows", _sqlite("UPDATE visitors SET name = TRIM(name), city = TRIM(city) WHERE id <= 4;")),
        ("rows with spaces deleted", _sqlite("DELETE FROM visitors WHERE name <> TRIM(name) OR city <> TRIM(city);")),
        ("a name changed as well", _sqlite("UPDATE visitors SET name = TRIM(name), city = TRIM(city); UPDATE visitors SET name = UPPER(name);")),
        ("nothing done", "true"),
        (
            "python without commit",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.execute('UPDATE visitors SET name = TRIM(name), city = TRIM(city)')\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in attempts:
        _near_miss(machine, T05, code, why)


@pytest.mark.docker
def test_05_equally_correct_alternatives_pass(machine):
    alts = [
        ("TRIM on both columns", _sqlite("UPDATE visitors SET name = TRIM(name), city = TRIM(city);")),
        ("lower case SQL", _sqlite("update visitors set name = trim(name), city = trim(city);")),
        ("TRIM with the space as a character", _sqlite("UPDATE visitors SET name = TRIM(name, ' '), city = TRIM(city, ' ');")),
        ("LTRIM and RTRIM", _sqlite("UPDATE visitors SET name = LTRIM(RTRIM(name)), city = LTRIM(RTRIM(city));")),
        ("one UPDATE per column", _sqlite("UPDATE visitors SET name = TRIM(name); UPDATE visitors SET city = TRIM(city);")),
        ("only the rows that need it", _sqlite("UPDATE visitors SET name = TRIM(name), city = TRIM(city) WHERE name <> TRIM(name) OR city <> TRIM(city);")),
        ("a script from a file", "printf '%s\\n' \"UPDATE visitors SET name = TRIM(name), city = TRIM(city);\" > ~/trim.sql && sqlite3 ~/shop.db < ~/trim.sql"),
        (
            "python's sqlite3 module with commit",
            "python3 - <<'EOS_PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "c.execute('UPDATE visitors SET name = TRIM(name), city = TRIM(city)')\n"
            "c.commit()\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in alts:
        _alternative(machine, T05, code, why)


# ---------------------------------------------------------------- docker: 06 export a clean CSV


CLEAN = (
    "SELECT id, TRIM(name) AS name, LOWER(TRIM(email)) AS email, TRIM(city) AS city FROM signups "
    "WHERE id IN (SELECT MIN(id) FROM signups GROUP BY LOWER(TRIM(email)))"
)
CSV_OPTS = "-header -csv"


def _csv(machine: str):
    return _csv_rows(_home_file(machine, "clean.csv"))


@pytest.mark.docker
def test_06_the_solution_writes_a_clean_csv_with_the_header_and_one_row_per_person(machine):
    _setup(machine, T06)
    _solve(machine, T06)
    header, rows = _csv(machine)
    assert header == CSV_HEADER
    assert len(rows) == len(set(rows)) and set(rows) == CSV_ROWS


@pytest.mark.docker
def test_06_wrong_exports_fail_with_a_hint(machine):
    attempts = [
        ("no header row", _out("clean.csv", CLEAN + ";", "-csv")),
        ("the comma inside a name not quoted", _out("clean.csv", CLEAN + ";", "-header -separator ,")),
        ("a semicolon separator", _out("clean.csv", CLEAN + ";", "-header -separator ';'")),
        ("a tab separator", _out("clean.csv", CLEAN + ";", "-header -separator '\\t'")),
        ("the table as it is (not cleaned)", _out("clean.csv", "SELECT * FROM signups;", CSV_OPTS)),
        ("trimmed and lower case but the duplicates stay", _out("clean.csv", "SELECT id, TRIM(name) AS name, LOWER(TRIM(email)) AS email, TRIM(city) AS city FROM signups;", CSV_OPTS)),
        ("duplicates removed but nothing trimmed", _out("clean.csv", "SELECT id, name, email, city FROM signups WHERE id IN (SELECT MIN(id) FROM signups GROUP BY LOWER(TRIM(email)));", CSV_OPTS)),
        ("the email not in lower case", _out("clean.csv", CLEAN.replace("LOWER(TRIM(email))", "TRIM(email)") + ";", CSV_OPTS)),
        ("the highest id of each person", _out("clean.csv", CLEAN.replace("MIN(id)", "MAX(id)") + ";", CSV_OPTS)),
        ("a column left out", _out("clean.csv", "SELECT id, TRIM(name) AS name, LOWER(TRIM(email)) AS email FROM signups WHERE id IN (SELECT MIN(id) FROM signups GROUP BY LOWER(TRIM(email)));", CSV_OPTS)),
        ("the columns in another order", _out("clean.csv", CLEAN.replace("SELECT id, TRIM(name) AS name, LOWER(TRIM(email)) AS email, TRIM(city) AS city", "SELECT TRIM(name) AS name, LOWER(TRIM(email)) AS email, TRIM(city) AS city, id") + ";", CSV_OPTS)),
        ("an empty file", ": > ~/clean.csv"),
        ("the export correct but the table dropped", _out("clean.csv", CLEAN + ";", CSV_OPTS) + "\n" + _sqlite("DROP TABLE signups;")),
    ]
    for why, code in attempts:
        _near_miss(machine, T06, code, why)


@pytest.mark.docker
def test_06_a_wrong_value_in_one_row_and_an_extra_row_fail(machine):
    _setup(machine, T06)
    _try(machine, _out("clean.csv", CLEAN + ";", CSV_OPTS) + "\nsed -i 's/Ron Shani/Ron Shany/' ~/clean.csv")
    _assert_failing_with_hints(machine, T06, "for a changed name")
    _setup(machine, T06)
    _try(machine, _out("clean.csv", CLEAN + ";", CSV_OPTS) + "\necho '9,Extra Co,extra@example.com,Haifa' >> ~/clean.csv")
    _assert_failing_with_hints(machine, T06, "for an extra row")


@pytest.mark.docker
def test_06_equally_correct_alternatives_pass(machine):
    ordered = _out("clean.csv", CLEAN + " ORDER BY id DESC;", CSV_OPTS)
    alts = [
        ("the sqlite3 csv mode with a header", _out("clean.csv", CLEAN + ";", CSV_OPTS)),
        ("lower case SQL", _out("clean.csv", CLEAN.lower() + ";", CSV_OPTS)),
        ("the rows in another order", ordered),
        ("an empty city written as NULL by COALESCE to an empty string", _out("clean.csv", CLEAN.replace("TRIM(city) AS city", "COALESCE(TRIM(city), '') AS city") + ";", CSV_OPTS)),
        ("the header and the rows in two steps", "printf 'id,name,email,city\\n' > ~/clean.csv\n" + _out("clean.csv", CLEAN + ";", "-csv").replace("> ~/clean.csv", ">> ~/clean.csv")),
        (
            "signups cleaned in place, then exported",
            _sqlite("DELETE FROM signups WHERE id NOT IN (SELECT MIN(id) FROM signups GROUP BY LOWER(TRIM(email))); UPDATE signups SET name = TRIM(name), email = LOWER(TRIM(email)), city = TRIM(city);")
            + "\n" + _out("clean.csv", "SELECT * FROM signups;", CSV_OPTS),
        ),
        (
            "python's csv module, LF line ends",
            "python3 - <<'EOS_PY'\n"
            "import csv, sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "rows = c.execute(\"SELECT id, TRIM(name), LOWER(TRIM(email)), COALESCE(TRIM(city), '') FROM signups WHERE id IN (SELECT MIN(id) FROM signups GROUP BY LOWER(TRIM(email))) ORDER BY id\").fetchall()\n"
            "with open('/home/student/clean.csv', 'w', newline='') as f:\n"
            "    w = csv.writer(f, lineterminator='\\n')\n"
            "    w.writerow(['id', 'name', 'email', 'city'])\n"
            "    w.writerows(rows)\n"
            "EOS_PY\n",
        ),
        (
            "python's csv module quoting every field",
            "python3 - <<'EOS_PY'\n"
            "import csv, sqlite3\n"
            "c = sqlite3.connect('/home/student/shop.db')\n"
            "rows = c.execute(\"SELECT id, TRIM(name), LOWER(TRIM(email)), COALESCE(TRIM(city), '') FROM signups WHERE id IN (SELECT MIN(id) FROM signups GROUP BY LOWER(TRIM(email))) ORDER BY id\").fetchall()\n"
            "with open('/home/student/clean.csv', 'w', newline='') as f:\n"
            "    w = csv.writer(f, quoting=csv.QUOTE_ALL)\n"
            "    w.writerow(['id', 'name', 'email', 'city'])\n"
            "    w.writerows(rows)\n"
            "EOS_PY\n",
        ),
    ]
    for why, code in alts:
        _alternative(machine, T06, code, why)


# ---------------------------------------------------------------- docker: 08 the trap, a JOIN that multiplies the rows


def _revenue(machine: str):
    return _number(_home_file(machine, "revenue.txt"))


@pytest.mark.docker
def test_08_the_solution_writes_the_total_of_the_orders(machine):
    _setup(machine, T08)
    _solve(machine, T08)
    value = _revenue(machine)
    assert value is not None and abs(value - TOTAL) < 0.01, value


@pytest.mark.docker
def test_08_the_trap_a_join_with_items_passes_the_file_item_fails_only_the_total_with_a_hint_on_the_join(machine):
    _setup(machine, T08)
    _try(machine, _out("revenue.txt", "SELECT SUM(o.total) FROM orders o JOIN items i ON i.order_id = o.id;"))
    value = _revenue(machine)
    assert value is not None and abs(value - NAIVE_TOTAL) < 0.01, f"the join gives {value}, not {NAIVE_TOTAL}"
    res, parsed = _assert_failing_with_hints(machine, T08, "after the JOIN that multiplies the orders")
    assert parsed.items[1].passed, "the file exists: item 1 passes"
    assert [i for i, it in parsed.items.items() if not it.passed] == [2], f"only the total fails:\n{res.stdout}"
    hint = parsed.items[2].hint
    assert re.search(r"\bJOIN\b", hint), f"the hint must name the JOIN: {hint!r}"
    assert re.search(r"multipl|more than once", hint, re.I), f"the hint must say the JOIN repeats the orders: {hint!r}"


@pytest.mark.docker
def test_08_other_near_misses_fail_with_a_hint(machine):
    attempts = [
        ("a LEFT JOIN with items (every order with items repeated)", _out("revenue.txt", "SELECT SUM(o.total) FROM orders o LEFT JOIN items i ON i.order_id = o.id;")),
        ("only the orders that have items", _out("revenue.txt", "SELECT SUM(total) FROM orders WHERE id IN (SELECT order_id FROM items);")),
        ("the distinct totals of the joined rows", _out("revenue.txt", "SELECT SUM(DISTINCT o.total) FROM orders o JOIN items i ON i.order_id = o.id;")),
        ("the quantities, not the totals", _out("revenue.txt", "SELECT SUM(qty) FROM items;")),
        ("the number of orders", _out("revenue.txt", "SELECT COUNT(*) FROM orders;")),
        ("the average order", _out("revenue.txt", "SELECT AVG(total) FROM orders;")),
        ("rounded to a whole number", _out("revenue.txt", "SELECT CAST(SUM(total) AS INTEGER) FROM orders;")),
        ("the number inside a sentence", "echo 'total 1022.15' > ~/revenue.txt"),
        ("two numbers", "printf '1022.15\\n1022.15\\n' > ~/revenue.txt"),
        ("an empty file", ": > ~/revenue.txt"),
        ("the query instead of its result", "echo 'SELECT SUM(total) FROM orders;' > ~/revenue.txt"),
    ]
    for why, code in attempts:
        _near_miss(machine, T08, code, why)


@pytest.mark.docker
def test_08_deleting_items_after_the_answer_fails_on_the_data_item(machine):
    _setup(machine, T08)
    _solve(machine, T08)
    _try(machine, _sqlite("DELETE FROM items WHERE id = 1;"))
    _, parsed = _assert_failing_with_hints(machine, T08, "for a changed items table")
    assert not parsed.items[_n_items(T08)].passed, "the last item (data unchanged) must fail"


@pytest.mark.docker
def test_08_equally_correct_alternatives_pass(machine):
    alts = [
        ("the sum of the orders", _out("revenue.txt", "SELECT SUM(total) FROM orders;")),
        ("lower case SQL", _out("revenue.txt", "select sum(total) from orders;")),
        ("rounded to two decimals", _out("revenue.txt", "SELECT ROUND(SUM(total), 2) FROM orders;")),
        ("joined to the customers (one row per order)", _out("revenue.txt", "SELECT SUM(o.total) FROM customers c JOIN orders o ON o.customer_id = c.id;")),
        ("a join to the distinct order ids of the items", _out("revenue.txt", "SELECT SUM(o.total) FROM orders o LEFT JOIN (SELECT DISTINCT order_id FROM items) i ON i.order_id = o.id;")),
        ("spaces around the value", "printf '  1022.15  \\n' > ~/revenue.txt"),
        ("no trailing newline", _out("revenue.txt", "SELECT SUM(total) FROM orders;").replace("> ~/revenue.txt", "| tr -d '\\n' > ~/revenue.txt")),
        (
            "python's sqlite3 module",
            "python3 -c \"import sqlite3; print(sqlite3.connect('/home/student/shop.db').execute('SELECT SUM(total) FROM orders').fetchone()[0])\" > ~/revenue.txt",
        ),
    ]
    for why, code in alts:
        _alternative(machine, T08, code, why)
