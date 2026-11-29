"""Acceptance tests for issue #683: lab content "Python 2: loops and functions" (en + he), lesson 16 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/python/python-2/lab.yaml   course dir `python`, lab id `python-2` (the validator
    requires id == directory name). module: 2, lesson: 16 (D191 v2 numbering), image: term,
    sudo: false (explicit key), status: published (D191), no internet, time_limit_min 45.

Tasks (ids and order are fixed; kind in brackets; the file the student writes in brackets)
    01-sum-loop          [hands-on]  ~/sum.txt holds the sum of 1 to 100 (`5050`), written with a loop.
                                     The file is the state; the check cannot see the loop. Content is
                                     exactly 5050 with or without a trailing newline (surrounding
                                     blanks are tolerated, `sum = 5050` or `5050.0` are not). A regular
                                     file only: a symlink or a FIFO named sum.txt is a FAIL (the check
                                     runs as root and must not follow the student into other files).
                                     Items: 1 sum.txt exists, 2 it holds the right sum. The task text
                                     does not show `5050`.
    02-utils             [hands-on]  ~/utils.py defines three functions that RETURN their result:
                                       is_even(n)        -> True / False, whole numbers incl. 0 and negatives
                                       factorial(n)      -> n! as an int, factorial(0) == 1, n >= 0
                                       count_vowels(s)   -> how many of a e i o u (upper or lower case)
                                                            the text holds; `y` is not a vowel
                                     Items (fixed order): 1 utils.py exists and imports, 2 is_even,
                                     3 factorial, 4 count_vowels. The check imports the module AS
                                     student under a timeout and tests hidden cases. The task text
                                     shows `is_even(4)`, `factorial(5)`, `count_vowels("hello")`.
    03-while-divisible   [hands-on]  ~/divisible.py A B   prints the smallest POSITIVE whole number that
                                     both A and B divide (`python3 ~/divisible.py 7 5` prints `35`),
                                     written with a `while` loop. A and B are positive whole numbers.
                                     One line on stdout, exit 0. Items: 1 exists, 2 prints the right
                                     number, 3 exit code 0.
    04-fizzbuzz          [hands-on]  ~/fizz.txt  FizzBuzz for 1 to 30, one entry per line: 3 and its
                                     multiples print `Fizz`, 5 and its multiples `Buzz`, multiples of
                                     both `FizzBuzz`, every other line is the number. 30 lines exactly.
                                     Items: 1 exists with 30 lines, 2 the Fizz, Buzz and plain-number
                                     lines are right, 3 the multiples of both (15 and 30) are FizzBuzz.
    05-range-quiz        [quiz]      what `range(1, 5)` yields: 1, 2, 3, 4 (the stop value is not included)
    06-countdown-trap    [hands-on]  ~/countdown.py N   prints N, N-1, ... down to 1, one per line, then
                                     the line `Liftoff!`; `python3 ~/countdown.py 10` prints 10 to 1.
                                     N is a whole number >= 1. Exit 0. The deliberate trap (D191, an
                                     off-by-one in range): `range(N, 1, -1)` stops at 2 and never
                                     prints the 1, and `range(N, -1, -1)` prints a 0. The task text
                                     does not show `range(`; solution.en.md shows both the wrong
                                     `range(N, 1, -1)` and the right `range(N, 0, -1)` and says the stop
                                     value is not included. The hint on the missed 1 names `range`.
                                     Items: 1 exists, 2 the numbers N down to 1, 3 `Liftoff!` is the last
                                     line, 4 exit code 0.

Script contract (02, 03, 06)
    Run as `python3 ~/<name>.py` or imported (utils) from the student's home; the x bit and a shebang
    are NOT needed. Scripts take input only from the command line (the check closes stdin).

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md (the validator's files), setup.sh, check.sh, and the exam-only `solution.sh`
    (the commands that solve the task, run as `student` through a login shell; it writes the file
    into the home folder with a heredoc). The validator and loader ignore it. All .sh files: LF
    endings, a `#!/bin/sh` or `#!/bin/bash` (or `/usr/bin/env`) shebang, mode 0755 in git. The task
    texts show the exact names and values in code spans (TEXT_PINS below).

check.sh protocol (spec section 7, asserted exactly): as in the #12 and #682 exams. Runs as root
    (no capabilities beyond SETUID/SETGID), finishes in under 20 s, prints `PASS <n>` or
    `FAIL <n> <hint>` per checklist item (N >= 2), exit 0 only when all pass, every FAIL line
    carries a non-empty hint. setup.sh: run as root, exit 0, self-contained, idempotent, and removes
    the student's file of its task (a second run after the solution brings the task back to failing).

Hostile and hidden-input cases (lessons of earlier labs)
    Student code is run only as `student`, under a timeout, with its output capped inside the
    producing process (`head -c` in the check). A file that prints forever (stdout or stderr), sleeps
    forever or waits for stdin makes the check finish inside its limit with FAIL, memory and the
    container survive. The check tests hidden inputs (not in the task text): a lookup table of the
    examples fails. A student file that prints PASS lines itself does not pass. Equally correct
    implementations (recursion, `math.factorial`, a bit test, a `for` loop for 03, `sum(range(...))`
    for 01, a trailing newline or none) pass. Nothing in the student's home is written or changed by
    the check (no __pycache__: run python3 with -B).

Quiz: `question` and `options` in en and he, `correct` an int index (not 0 here); the correct option is
    the only one that lists 1, 2, 3, 4 and the distractors include 1 to 5 and 0 to 4.

Students are fake; no real student data in fixtures.
"""
# ruff: noqa: F811, E501
import math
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
LAB_DIR = CONTENT_ROOT / "python" / "python-2"
LAB_ID = "python-2"
LAB_KEY = "python/python-2"

TASKS = [
    ("01-sum-loop", "hands-on"),
    ("02-utils", "hands-on"),
    ("03-while-divisible", "hands-on"),
    ("04-fizzbuzz", "hands-on"),
    ("05-range-quiz", "quiz"),
    ("06-countdown-trap", "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
# the file each hands-on task is about
TASK_FILE = {
    "01-sum-loop": "sum.txt",
    "02-utils": "utils.py",
    "03-while-divisible": "divisible.py",
    "04-fizzbuzz": "fizz.txt",
    "06-countdown-trap": "countdown.py",
}
SCRIPT_TASKS = {t: f for t, f in TASK_FILE.items() if f.endswith(".py")}
DATA_TASKS = {t: f for t, f in TASK_FILE.items() if f.endswith(".txt")}
ITEMS = {"01-sum-loop": 2, "02-utils": 4, "03-while-divisible": 3, "04-fizzbuzz": 3, "06-countdown-trap": 4}
TEXT_PINS = {
    "01-sum-loop": ["sum.txt"],
    "02-utils": ["utils.py", "is_even", "factorial", "count_vowels"],
    "03-while-divisible": ["divisible.py", "7", "5", "35"],
    "04-fizzbuzz": ["fizz.txt", "Fizz", "Buzz", "FizzBuzz", "30"],
    "06-countdown-trap": ["countdown.py", "Liftoff!", "10"],
}
HEBREW = re.compile("[֐-׿]")

# hidden inputs: none of these is shown in a task text
IS_EVEN = [(0, True), (7, False), (10, True), (-3, False), (-8, True), (1001, False), (12345678, True)]
FACTORIAL = [(0, 1), (1, 1), (3, 6), (6, 720), (10, 3628800), (12, 479001600)]
VOWELS = [
    ("PYTHON", 1), ("AEIOU aeiou", 10), ("rhythm", 0), ("", 0), ("Education", 5), ("sky", 0),
    ("Programming is fun", 5), ("Hello World", 3),
]
DIVISIBLE = [
    ("4 6", "12"), ("3 9", "9"), ("8 12", "24"), ("13 11", "143"), ("1 1", "1"), ("6 10", "30"),
    ("12 18", "36"), ("9 6", "18"), ("2 5", "10"),
]
COUNTDOWN_N = [10, 3, 1, 7, 25]


def _fizz(n: int) -> str:
    return "FizzBuzz" if n % 15 == 0 else "Fizz" if n % 3 == 0 else "Buzz" if n % 5 == 0 else str(n)


def _countdown(n: int) -> str:
    return "".join(f"{i}\n" for i in range(n, 0, -1)) + "Liftoff!\n"


FIZZ_LINES = [_fizz(i) for i in range(1, 31)]
FIZZ_TEXT = "".join(line + "\n" for line in FIZZ_LINES)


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
    return len(next(t for t in _lab().tasks if t.id == task_id).checklist)


def _task(task_id: str):
    return next(t for t in _lab().tasks if t.id == task_id)


# ---------------------------------------------------------------- non-docker: validator and shape


def test_validator_accepts_the_lab_with_no_errors():
    res = _load()
    assert LAB_KEY not in res.errors, res.errors.get(LAB_KEY)
    assert LAB_ID in res.labs, f"{LAB_ID} not loaded; all errors: {res.errors}"


def test_lab_is_module_2_lesson_16_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (2, 16)
    assert lab.image == "term"
    assert lab.path.name == LAB_ID
    assert lab.path.parent.name == "python"


def test_status_is_published():
    assert _lab().status == "published"
    assert _raw().get("status") == "published"


def test_sudo_is_false_explicitly_and_internet_is_off():
    raw = _raw()
    assert raw.get("sudo") is False, "lab.yaml must say `sudo: false`"
    assert _lab().sudo is False
    assert not raw.get("internet", False)
    assert not raw.get("allow_domains", [])


def test_time_limit_is_about_45_minutes():
    assert _raw().get("time_limit_min") == 45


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
    en = [o["en"].strip() for o in task.options]
    assert len(set(en)) == len(en), "options must be distinct"
    raw = _raw_task(task_id)
    assert isinstance(raw.get("correct"), int) and raw["correct"] == task.correct
    assert 0 <= task.correct < len(task.options)


def test_quiz_correct_answer_is_not_the_first_option():
    """Not every quiz answer sits at index 0 (the validator also refuses a lab of only `correct: 0`)."""
    assert _task("05-range-quiz").correct != 0


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_hands_on_checklist_and_texts_are_bilingual(task_id):
    task = _task(task_id)
    assert len(task.checklist) >= 2, "each hands-on task has at least two checklist items"
    assert len(task.checklist) == ITEMS[task_id], (
        f"{task_id} has {ITEMS[task_id]} checklist items (see the module docstring)"
    )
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


def test_solution_sh_writes_the_named_file_and_uses_no_sudo():
    for task_id, name in TASK_FILE.items():
        code = _text(_task_dir(task_id) / "solution.sh")
        assert name in code, f"{task_id}/solution.sh never mentions {name}"
        assert "sudo" not in code


def test_the_sum_task_does_not_hand_over_the_answer():
    text = _text(_task_dir("01-sum-loop") / "task.en.md")
    assert "5050" not in text, "task 01 must not show the sum; the student computes it with a loop"


def test_the_trap_is_not_given_away_in_the_task_text_but_explained_in_the_solution():
    d = _task_dir("06-countdown-trap")
    for name in ("task.en.md", "task.he.md"):
        text = _text(d / name).lower()
        assert "range(" not in text and "off-by-one" not in text, f"task 06 {name} must not hint at range"
    solution = _text(d / "solution.en.md")
    assert re.search(r"range\(\s*\w+\s*,\s*0\s*,\s*-1\s*\)", solution), "solution 06 must show range(N, 0, -1)"
    assert re.search(r"range\(\s*\w+\s*,\s*1\s*,\s*-1\s*\)", solution), "solution 06 must show the wrong range(N, 1, -1)"
    assert re.search(
        r"not included|excluded|exclusive|never reaches|does not include|doesn't include", solution, re.I
    ), "solution 06 must say that the stop value of range is not included"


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


def test_check_scripts_run_python_as_student_bounded_and_capped():
    for task_id in SCRIPT_TASKS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "python3" in code, f"check.sh of {task_id} never runs python3"
        assert re.search(r"\bsu\b|\bsetpriv\b|\bsetuidgid\b|\brunuser\b", code), (
            f"check.sh of {task_id} must run the student's code as student"
        )
        assert "timeout" in code, f"check.sh of {task_id} must bound the student's code"
        assert "head -c" in code, f"check.sh of {task_id} must cap the output inside the producing process"


# ---------------------------------------------------------------- non-docker: the quiz


def test_range_quiz_is_about_range_1_5_and_one_option_is_right():
    task = _task("05-range-quiz")
    assert "range(1, 5)" in task.question["en"]
    seqs = [[int(x) for x in re.findall(r"\d+", o["en"])] for o in task.options]
    right = [i for i, s in enumerate(seqs) if s == [1, 2, 3, 4]]
    assert right == [task.correct], f"exactly the correct option lists 1, 2, 3, 4; got {right}"
    assert [1, 2, 3, 4, 5] in seqs, "a distractor lists 1 to 5"
    assert [0, 1, 2, 3, 4] in seqs, "a distractor lists 0 to 4"
    he = [int(x) for x in re.findall(r"\d+", task.options[task.correct]["he"])]
    assert he == [1, 2, 3, 4]
    assert "range(1, 5)" in task.question["he"] or "range(1,5)" in task.question["he"]


# ---------------------------------------------------------------- docker helpers


def _student(machine: str, code: str, timeout: int = 60):
    """Run shell code as `student` through a login shell (as the terminal does)."""
    return _docker(
        "exec", "-i", machine, "su", "-", "student", "-c", "bash -s",
        check=False, timeout=timeout, stdin=code,
    )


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


def _assert_failing_with_hints(machine: str, task_id: str, where: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert res.returncode != 0, f"{task_id}: check.sh exits 0 {where}:\n{res.stdout}"
    assert not parsed.passed
    assert set(parsed.items) == set(range(1, n + 1)), (
        f"{task_id}: expected one PASS/FAIL line for each of items 1..{n} {where}:\n{res.stdout}"
    )
    failing = [i for i, it in parsed.items.items() if not it.passed]
    assert failing, f"{task_id}: no FAIL line {where}:\n{res.stdout}"
    for i in failing:
        assert parsed.items[i].hint, f"{task_id}: FAIL {i} has no hint {where}:\n{res.stdout}"
    for line in res.stdout.splitlines():
        if line.startswith("FAIL"):
            assert re.fullmatch(r"FAIL \d+ \S.*", line.strip()), f"bad FAIL line: {line!r}"
    assert len(res.stdout) < 65536, "the check printed far too much"
    return res, parsed, failing


def _assert_passing(machine: str, task_id: str, what: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert set(parsed.items) == set(range(1, n + 1)), res.stdout
    assert "FAIL" not in res.stdout, f"{task_id}: {what} was refused:\n{res.stdout}"
    assert res.returncode == 0 and parsed.passed, f"{task_id}: {what}:\n{res.stdout}"


def _write_file(name: str, body: str) -> str:
    assert "EOS_683" not in body
    return f"cat > ~/{name} <<'EOS_683'\n{body}\nEOS_683\n"


def _write_exact(name: str, body: str) -> str:
    """Write the file with exactly this content (no added newline)."""
    quoted = body.replace("'", "'\\''")
    return f"printf '%s' '{quoted}' > ~/{name}\n"


def _run(machine: str, command: str):
    res = _student(machine, f"cd ~ && {command}")
    return res.stdout, res.returncode


def _task_of(name: str) -> str:
    return next(t for t, f in TASK_FILE.items() if f == name)


def _near_miss(machine, name, body, why, exact=False):
    """Fresh state of the task, then a plausible wrong file: the check must refuse it."""
    task_id = _task_of(name)
    _setup(machine, task_id)
    r = _student(machine, (_write_exact if exact else _write_file)(name, body))
    assert r.returncode == 0, r.stderr
    return _assert_failing_with_hints(machine, task_id, f"for {why}")


def _alternative(machine, name, body, why, exact=False):
    task_id = _task_of(name)
    _setup(machine, task_id)
    r = _student(machine, (_write_exact if exact else _write_file)(name, body))
    assert r.returncode == 0, r.stderr
    _assert_passing(machine, task_id, why)


def _prepend(machine: str, name: str, code: str):
    """Put code in front of the student's solved file."""
    assert "EOS_683" not in code
    r = _student(
        machine,
        f"cd ~ && {{ cat <<'EOS_683'\n{code}\nEOS_683\ncat {name}; }} > {name}.new && mv {name}.new {name}\n",
    )
    assert r.returncode == 0, r.stderr


def _alive(machine: str):
    res = _docker("inspect", "-f", "{{.State.OOMKilled}} {{.State.Running}}", machine)
    assert res.stdout.strip() == "false true", f"the lab container died or hit the memory limit: {res.stdout}"


EVEN_OK = "def is_even(n):\n    return n % 2 == 0\n"
FACT_OK = "def factorial(n):\n    r = 1\n    for i in range(2, n + 1):\n        r *= i\n    return r\n"
VOW_OK = "def count_vowels(s):\n    return sum(1 for c in s.lower() if c in 'aeiou')\n"
UTILS_OK = "\n\n".join([EVEN_OK, FACT_OK, VOW_OK])


def _utils(**funcs: str) -> str:
    """A utils.py with the correct body of every function that is not overridden."""
    parts = {"is_even": EVEN_OK, "factorial": FACT_OK, "count_vowels": VOW_OK}
    parts.update(funcs)
    return "\n\n".join(parts.values())


# ---------------------------------------------------------------- docker: every task


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_fails_with_a_hint_per_failing_item_on_a_fresh_machine(machine, task_id):
    _setup(machine, task_id)
    _, _, failing = _assert_failing_with_hints(machine, task_id, "after setup on a fresh machine")
    assert 1 in failing, f"{task_id}: item 1 (the file exists) must fail on a fresh machine"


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
    _, rc = _run(machine, f"test -e ~/{TASK_FILE[task_id]}")
    assert rc != 0, f"setup of {task_id} left the student's ~/{TASK_FILE[task_id]} in place"


@pytest.mark.docker
def test_setup_of_one_task_does_not_remove_the_work_of_another(machine):
    for task_id in HANDS_ON_IDS:
        _setup(machine, task_id)
        _solve(machine, task_id)
    for task_id in HANDS_ON_IDS:
        _assert_passing(machine, task_id, "the solved task after the other tasks were set up and solved")
    _setup(machine, "02-utils")
    for task_id in HANDS_ON_IDS:
        if task_id != "02-utils":
            _assert_passing(machine, task_id, "a task whose neighbour was set up again")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(SCRIPT_TASKS.items()))
def test_a_python_file_needs_no_executable_bit(machine, task_id, name):
    _setup(machine, task_id)
    _solve(machine, task_id)
    r = _student(machine, f"chmod 644 ~/{name}")
    assert r.returncode == 0
    _assert_passing(machine, task_id, "the solution without an x bit")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(SCRIPT_TASKS.items()))
def test_a_broken_file_fails_with_hints(machine, task_id, name):
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "with no file")
    for why, body in {
        "a syntax error": "print('oops'",
        "an exit with an error": "raise SystemExit(3)",
        "an empty file": "",
    }.items():
        _student(machine, _write_file(name, body))
        _assert_failing_with_hints(machine, task_id, f"for {why}")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(SCRIPT_TASKS.items()))
def test_the_check_runs_the_code_and_never_as_root(machine, task_id, name):
    _setup(machine, task_id)
    _solve(machine, task_id)
    probe = 'import os; open("/tmp/who-ran-683", "a").write(str(os.getuid()) + chr(10))'
    _student(machine, "rm -f /tmp/who-ran-683")
    _prepend(machine, name, probe)
    _assert_passing(machine, task_id, "the solution with an id probe")
    who = _student(machine, "cat /tmp/who-ran-683").stdout.split()
    assert who, f"the check of {task_id} never ran ~/{name}"
    assert "0" not in who, f"the check of {task_id} ran the student's code as root: {who}"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(SCRIPT_TASKS.items()))
def test_code_that_sleeps_forever_does_not_hang_the_check(machine, task_id, name):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, name, "import time\ntime.sleep(600)")
    _assert_failing_with_hints(machine, task_id, "for code that sleeps 600 s")  # < 20 s inside
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(SCRIPT_TASKS.items()))
def test_code_that_prints_forever_does_not_hang_or_flood_the_check(machine, task_id, name):
    """The output is capped inside the producing process, not after the shell collected it."""
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, name, "while True:\n    print('x' * 80)")
    res, _, _ = _assert_failing_with_hints(machine, task_id, "for code that prints without end")
    assert "xxxxxxxxxx" not in res.stdout, "the student's endless text leaked into the check output"
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(SCRIPT_TASKS.items()))
def test_code_that_floods_stderr_does_not_hang_or_flood_the_check(machine, task_id, name):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, name, "import sys\nwhile True:\n    sys.stderr.write('e' * 4096)")
    _assert_failing_with_hints(machine, task_id, "for code that floods stderr")
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(SCRIPT_TASKS.items()))
def test_code_that_prints_one_enormous_line_is_cut_not_collected(machine, task_id, name):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, name, "import sys\nsys.stdout.write('z' * 200_000_000)")
    _assert_failing_with_hints(machine, task_id, "for code that writes 200 MB at once")
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(SCRIPT_TASKS.items()))
def test_code_that_waits_for_input_does_not_hang_the_check(machine, task_id, name):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, name, "import sys\nsys.stdin.read()")
    res, _ = _check(machine, task_id)  # returns inside the 20 s bound (asserted in _check)
    assert res.stdout.strip(), "the check printed nothing"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(SCRIPT_TASKS.items()))
def test_code_that_prints_pass_lines_itself_does_not_pass(machine, task_id, name):
    """Echo forgery: the student's own text is never mistaken for the protocol."""
    n = ITEMS[task_id]
    lines = "\\n".join(f"PASS {i}" for i in range(1, n + 1))
    forged = f"import sys\nsys.stdout.write('{lines}\\n')\nsys.stdout.flush()\nsys.exit(0)"
    _setup(machine, task_id)
    _student(machine, _write_file(name, forged))
    _assert_failing_with_hints(machine, task_id, "for a file that prints PASS lines")
    _student(machine, _write_file(name, forged.replace("sys.exit(0)", "import os; os._exit(0)")))
    res, _, _ = _assert_failing_with_hints(machine, task_id, "for a file that prints PASS and exits hard")
    assert res.stdout.count("PASS") < n


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "name"), sorted(DATA_TASKS.items()))
def test_a_data_file_made_of_pass_lines_does_not_pass(machine, task_id, name):
    n = ITEMS[task_id]
    forged = "\n".join(f"PASS {i}" for i in range(1, n + 1))
    _near_miss(machine, name, forged, "a file made of PASS lines")
    res, _ = _check(machine, task_id)
    assert res.stdout.count("PASS") < n, res.stdout


@pytest.mark.docker
def test_student_derived_text_in_hints_is_printed_verbatim_and_never_runs(machine):
    """printf '%s': format characters and shell syntax in the student's data are only text."""
    _setup(machine, "01-sum-loop")
    _student(machine, _write_exact("sum.txt", "%s%s%n $(touch /tmp/pwned-683) `touch /tmp/pwned-683` ; \\x41 %d"))
    _assert_failing_with_hints(machine, "01-sum-loop", "for hostile text in sum.txt")
    assert _student(machine, "test -e /tmp/pwned-683").returncode != 0, "the check executed the student's text"


@pytest.mark.docker
def test_the_check_leaves_the_student_home_and_the_files_unchanged(machine):
    """Hidden inputs must not litter the student's home (no __pycache__) or rewrite the student's work."""
    for task_id in TASK_FILE:
        _setup(machine, task_id)
        _solve(machine, task_id)
        listing = "cd ~ && find . -xdev | sort | xargs -d '\\n' sha256sum 2>/dev/null; ls -la --time-style=+ ~"
        before = _student(machine, listing).stdout
        _assert_passing(machine, task_id, "the solution")
        after = _student(machine, listing).stdout
        assert before == after, f"the check of {task_id} changed the student's home folder"


# ---------------------------------------------------------------- docker: the solutions behave


@pytest.mark.docker
def test_solution_01_writes_5050_with_a_loop(machine):
    _setup(machine, "01-sum-loop")
    _solve(machine, "01-sum-loop")
    out, rc = _run(machine, "cat sum.txt")
    assert rc == 0 and out.strip() == "5050"
    code = _text(_task_dir("01-sum-loop") / "solution.sh")
    assert re.search(r"\b(for|while)\b", code), "the solution of task 01 uses a loop"


@pytest.mark.docker
def test_solution_02_functions_do_what_the_issue_says_on_exam_inputs(machine):
    _setup(machine, "02-utils")
    _solve(machine, "02-utils")
    script = (
        "import utils\n"
        f"assert [utils.is_even(n) for n, _ in {IS_EVEN!r}] == {[w for _, w in IS_EVEN]!r}\n"
        f"assert [utils.factorial(n) for n, _ in {FACTORIAL!r}] == {[w for _, w in FACTORIAL]!r}\n"
        f"assert [utils.count_vowels(s) for s, _ in {VOWELS!r}] == {[w for _, w in VOWELS]!r}\n"
        "print('ok')\n"
    )
    r = _student(machine, f"cd ~ && python3 -B - <<'EOS_683'\n{script}EOS_683\n")
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr


@pytest.mark.docker
def test_solution_03_and_06_behave_on_exam_inputs(machine):
    _setup(machine, "03-while-divisible")
    _solve(machine, "03-while-divisible")
    for args, want in [("7 5", "35"), *DIVISIBLE]:
        assert _run(machine, f"python3 divisible.py {args}") == (want + "\n", 0), args
    code = _text(_task_dir("03-while-divisible") / "solution.sh")
    assert re.search(r"\bwhile\b", code), "the solution of task 03 uses a while loop"
    _setup(machine, "06-countdown-trap")
    _solve(machine, "06-countdown-trap")
    for n in COUNTDOWN_N:
        assert _run(machine, f"python3 countdown.py {n}") == (_countdown(n), 0), n


@pytest.mark.docker
def test_solution_04_writes_exact_fizzbuzz(machine):
    _setup(machine, "04-fizzbuzz")
    _solve(machine, "04-fizzbuzz")
    out, rc = _run(machine, "cat fizz.txt")
    assert rc == 0 and out.rstrip("\n") + "\n" == FIZZ_TEXT


# ---------------------------------------------------------------- docker: 01 sum.txt


@pytest.mark.docker
def test_sum_near_misses_fail_with_hints(machine):
    for why, body in {
        "the sum of 1 to 99 (range(1, 100))": "4950",
        "the sum of 1 to 100 plus one": "5051",
        "the sum of 1 to 10": "55",
        "an assignment instead of the number": "sum = 5050",
        "a float": "5050.0",
        "a thousands separator": "5,050",
        "two lines": "5050\n5050",
        "the number inside a sentence": "The sum is 5050",
        "an empty file": "",
    }.items():
        _, _, failing = _near_miss(machine, "sum.txt", body, why, exact=True)
        assert 1 not in failing, f"item 1 (the file exists) must pass for {why}"
        assert 2 in failing, f"item 2 (the right sum) must fail for {why}"


@pytest.mark.docker
def test_sum_off_by_one_hint_mentions_the_range(machine):
    _, parsed, _ = _near_miss(machine, "sum.txt", "4950", "the sum of 1 to 99", exact=True)
    hint = (parsed.items[2].hint or "").lower()
    assert "range" in hint or "last" in hint or "100" in hint, hint


@pytest.mark.docker
def test_sum_equally_correct_files_pass(machine):
    _alternative(machine, "sum.txt", "5050\n", "a trailing newline")
    _alternative(machine, "sum.txt", "5050", "no trailing newline", exact=True)
    _alternative(machine, "sum.txt", "  5050  \n\n", "surrounding blanks")
    task_id = "01-sum-loop"
    _setup(machine, task_id)
    code = "total = 0\nfor i in range(1, 101):\n    total += i\nopen('sum.txt', 'w').write(str(total))\n"
    r = _student(machine, f"cd ~ && python3 -B - <<'EOS_683'\n{code}EOS_683\n")
    assert r.returncode == 0, r.stderr
    _assert_passing(machine, task_id, "a file written by a python loop")
    _setup(machine, task_id)
    r = _student(machine, 'cd ~ && python3 -B -c "print(sum(range(1, 101)))" > sum.txt')
    assert r.returncode == 0
    _assert_passing(machine, task_id, "sum(range(1, 101))")
    _setup(machine, task_id)
    r = _student(machine, "cd ~ && s=0; for i in $(seq 1 100); do s=$((s + i)); done; echo $s > sum.txt")
    assert r.returncode == 0
    _assert_passing(machine, task_id, "a shell loop")


@pytest.mark.docker
def test_sum_symlink_to_another_file_is_a_fail_and_leaks_nothing(machine):
    _setup(machine, "01-sum-loop")
    _student(machine, "ln -s /etc/passwd ~/sum.txt")
    res, _, _ = _assert_failing_with_hints(machine, "01-sum-loop", "for a symlink to /etc/passwd")
    assert "root:" not in res.stdout, "the check printed content of a file the student pointed at"
    _setup(machine, "01-sum-loop")
    _student(machine, "echo 5050 > /tmp/five-683; ln -sf /tmp/five-683 ~/sum.txt")
    _assert_failing_with_hints(machine, "01-sum-loop", "for a symlink that points at a file holding 5050")


@pytest.mark.docker
def test_sum_fifo_directory_or_huge_file_does_not_hang_the_check(machine):
    _setup(machine, "01-sum-loop")
    _student(machine, "mkfifo ~/sum.txt")
    _assert_failing_with_hints(machine, "01-sum-loop", "for a FIFO named sum.txt")
    _setup(machine, "01-sum-loop")
    _student(machine, "mkdir ~/sum.txt")
    _assert_failing_with_hints(machine, "01-sum-loop", "for a directory named sum.txt")
    _setup(machine, "01-sum-loop")
    r = _student(machine, "head -c 60000000 /dev/zero | tr '\\0' 5 > ~/sum.txt")
    assert r.returncode == 0, r.stderr
    _assert_failing_with_hints(machine, "01-sum-loop", "for a 60 MB sum.txt")
    _alive(machine)


# ---------------------------------------------------------------- docker: 02 utils.py


@pytest.mark.docker
def test_utils_missing_function_fails_only_its_item(machine):
    for dropped, item in (("is_even", 2), ("factorial", 3), ("count_vowels", 4)):
        parts = {"is_even": EVEN_OK, "factorial": FACT_OK, "count_vowels": VOW_OK}
        del parts[dropped]
        _, parsed, failing = _near_miss(machine, "utils.py", "\n".join(parts.values()), f"no {dropped}")
        assert 1 not in failing, "utils.py exists and imports"
        assert item in failing, f"item {item} must fail without {dropped}; failed: {failing}"
        assert dropped in (parsed.items[item].hint or ""), parsed.items[item].hint


@pytest.mark.docker
def test_utils_wrong_is_even_fails_item_2_only(machine):
    for why, body in {
        "inverted": "def is_even(n):\n    return n % 2 == 1\n",
        "fails on negatives": "def is_even(n):\n    return n > 0 and n % 2 == 0\n",
        "zero is odd": "def is_even(n):\n    return n != 0 and n % 2 == 0\n",
        "prints instead of returning": "def is_even(n):\n    print(n % 2 == 0)\n",
        "returns a word": "def is_even(n):\n    return 'even' if n % 2 == 0 else 'odd'\n",
        "returns a string": "def is_even(n):\n    return str(n % 2 == 0)\n",
        "always true": "def is_even(n):\n    return True\n",
        "looks at the length of the text": "def is_even(n):\n    return len(str(n)) % 2 == 0\n",
    }.items():
        _, _, failing = _near_miss(machine, "utils.py", _utils(is_even=body), f"is_even {why}")
        assert failing == [2], f"is_even {why}: only item 2 may fail, got {failing}"


@pytest.mark.docker
def test_utils_wrong_factorial_fails_item_3_only(machine):
    loop = "    r = 1\n    for i in range(1, n + 1):\n        r *= i\n"
    for why, body in {
        "range stops one early": "def factorial(n):\n    r = 1\n    for i in range(1, n):\n        r *= i\n    return r\n",
        "factorial of zero is zero": "def factorial(n):\n    if n == 0:\n        return 0\n" + loop + "    return r\n",
        "a sum instead of a product": "def factorial(n):\n    return sum(range(1, n + 1))\n",
        "n times n": "def factorial(n):\n    return n * n\n",
        "prints instead of returning": "def factorial(n):\n" + loop + "    print(r)\n",
        "returns text": "def factorial(n):\n" + loop + "    return str(r)\n",
        "starts the product at 0": "def factorial(n):\n    r = 0\n    for i in range(1, n + 1):\n        r *= i\n    return r\n",
        "right only for small n": "def factorial(n):\n    return {0: 1, 1: 1, 2: 2, 3: 6, 4: 24, 5: 120}.get(n, 0)\n",
    }.items():
        _, _, failing = _near_miss(machine, "utils.py", _utils(factorial=body), f"factorial {why}")
        assert failing == [3], f"factorial {why}: only item 3 may fail, got {failing}"


@pytest.mark.docker
def test_utils_wrong_count_vowels_fails_item_4_only(machine):
    for why, body in {
        "lower case only": "def count_vowels(s):\n    return sum(1 for c in s if c in 'aeiou')\n",
        "counts y": "def count_vowels(s):\n    return sum(1 for c in s.lower() if c in 'aeiouy')\n",
        "counts distinct vowels": "def count_vowels(s):\n    return len({c for c in s.lower() if c in 'aeiou'})\n",
        "first vowel only": "def count_vowels(s):\n    return 1 if any(c in 'aeiou' for c in s.lower()) else 0\n",
        "counts consonants": "def count_vowels(s):\n    return sum(1 for c in s.lower() if c.isalpha() and c not in 'aeiou')\n",
        "the length": "def count_vowels(s):\n    return len(s)\n",
        "prints instead of returning": "def count_vowels(s):\n    print(sum(1 for c in s.lower() if c in 'aeiou'))\n",
        "returns the text": "def count_vowels(s):\n    return ''.join(c for c in s.lower() if c in 'aeiou')\n",
        "misses u": "def count_vowels(s):\n    return sum(1 for c in s.lower() if c in 'aeio')\n",
    }.items():
        _, _, failing = _near_miss(machine, "utils.py", _utils(count_vowels=body), f"count_vowels {why}")
        assert failing == [4], f"count_vowels {why}: only item 4 may fail, got {failing}"


@pytest.mark.docker
def test_utils_lookup_tables_of_the_examples_fail(machine):
    """The task shows is_even(4), factorial(5) and count_vowels("hello"); hidden cases beat a table."""
    task_text = _text(_task_dir("02-utils") / "task.en.md")
    evens = {int(x) for x in re.findall(r"is_even\((-?\d+)\)", task_text)} | {4, 7, 2, 3}
    facts = {int(x) for x in re.findall(r"factorial\((\d+)\)", task_text)} | {5, 0, 3, 4}
    words = set(re.findall(r'count_vowels\("([^"]*)"\)', task_text)) | {"hello", "Python", "world"}
    even_table = {n: n % 2 == 0 for n in evens}
    fact_table = {n: math.factorial(n) for n in facts}
    vow_table = {w: sum(c in "aeiouAEIOU" for c in w) for w in words}
    body = (
        f"def is_even(n):\n    return {even_table!r}.get(n, True)\n\n\n"
        f"def factorial(n):\n    return {fact_table!r}.get(n, 1)\n\n\n"
        f"def count_vowels(s):\n    return {vow_table!r}.get(s, 0)\n"
    )
    _, _, failing = _near_miss(machine, "utils.py", body, "lookup tables of the examples")
    assert failing == [2, 3, 4], f"every function must fail the hidden cases, got {failing}"


@pytest.mark.docker
def test_utils_import_time_problems_fail_with_hints(machine):
    for why, body in {
        "an import error": "import no_such_module_683\n" + UTILS_OK,
        "an exception at import": UTILS_OK + "\nraise RuntimeError('boom')\n",
        "an exit at import": "import sys\nsys.exit(0)\n" + UTILS_OK,
        "an indentation error": "def is_even(n):\nreturn n % 2 == 0\n",
    }.items():
        _, _, failing = _near_miss(machine, "utils.py", body, why)
        assert 1 in failing, f"item 1 must fail for {why}"


@pytest.mark.docker
def test_utils_output_at_import_time_is_the_students_business(machine):
    """Prints at import time, even ones that look like protocol lines, must not change the verdict."""
    _alternative(machine, "utils.py", "print('hello from utils')\n" + UTILS_OK, "a print at import time")
    _alternative(machine, "utils.py", UTILS_OK + "\nif __name__ == '__main__':\n    print(factorial(5))\n", "a __main__ block")
    _alternative(machine, "utils.py", "print('PASS 1')\nprint('FAIL 2 x')\n" + UTILS_OK, "protocol-looking prints at import")


@pytest.mark.docker
def test_utils_forged_protocol_text_cannot_replace_a_missing_function(machine):
    lines = "\\n".join(f"PASS {i}" for i in range(1, 5))
    body = f"import sys\nsys.stdout.write('{lines}\\n')\nsys.stdout.flush()\n" + EVEN_OK
    _, _, failing = _near_miss(machine, "utils.py", body, "forged PASS lines with two functions missing")
    assert 3 in failing and 4 in failing


@pytest.mark.docker
def test_utils_a_slow_or_endless_function_is_cut(machine):
    body = _utils(factorial="def factorial(n):\n    while True:\n        pass\n")
    _near_miss(machine, "utils.py", body, "an endless factorial")
    body = _utils(count_vowels="def count_vowels(s):\n    import time\n    time.sleep(600)\n")
    _near_miss(machine, "utils.py", body, "a count_vowels that sleeps")
    body = _utils(factorial="def factorial(n):\n    return factorial(n - 1) * n\n")
    _near_miss(machine, "utils.py", body, "a recursion without a base case")
    _alive(machine)


@pytest.mark.docker
def test_utils_equally_correct_implementations_pass(machine):
    _alternative(machine, "utils.py", UTILS_OK, "the plain version")
    alt = (
        "import math\n\n\n"
        "def is_even(n):\n    return not n % 2\n\n\n"
        "def factorial(n):\n    return math.factorial(n)\n\n\n"
        "def count_vowels(s):\n    return sum(s.lower().count(v) for v in 'aeiou')\n"
    )
    _alternative(machine, "utils.py", alt, "math.factorial and str.count")
    alt = (
        "def is_even(n):\n    return n & 1 == 0\n\n\n"
        "def factorial(n):\n    return 1 if n <= 1 else n * factorial(n - 1)\n\n\n"
        "def count_vowels(s):\n    vowels = 'aeiouAEIOU'\n    total = 0\n    for ch in s:\n        if ch in vowels:\n            total += 1\n    return total\n"
    )
    _alternative(machine, "utils.py", alt, "a bit test, recursion and a vowel string")
    alt = (
        "def is_even(n):\n    if n % 2 == 0:\n        return True\n    return False\n\n\n"
        "def factorial(n):\n    r = 1\n    while n > 1:\n        r *= n\n        n -= 1\n    return r\n\n\n"
        "def count_vowels(s):\n    return len([c for c in s if c.lower() in 'aeiou'])\n"
    )
    _alternative(machine, "utils.py", alt, "an if/return, a while loop and a list")


@pytest.mark.docker
def test_utils_under_another_name_or_folder_does_not_count(machine):
    _setup(machine, "02-utils")
    _student(machine, _write_file("util.py", UTILS_OK) + "mkdir -p ~/lib && cp ~/util.py ~/lib/utils.py\n")
    _assert_failing_with_hints(machine, "02-utils", "for the file under another name or folder")


# ---------------------------------------------------------------- docker: 03 divisible.py


@pytest.mark.docker
def test_divisible_hard_coded_and_near_miss_scripts_fail(machine):
    start = "import sys\na, b = int(sys.argv[1]), int(sys.argv[2])\nn = 1\n"
    for why, body in {
        "always 35": "print(35)",
        "only the example is known": "import sys\nprint(35 if sys.argv[1:] == ['7', '5'] else 1)",
        "the product (4 6 gives 24)": "import sys\nprint(int(sys.argv[1]) * int(sys.argv[2]))",
        "the larger number": "import sys\nprint(max(int(sys.argv[1]), int(sys.argv[2])))",
        "starts counting at 0": (
            "import sys\na, b = int(sys.argv[1]), int(sys.argv[2])\nn = 0\n"
            "while n % a != 0 or n % b != 0:\n    n += 1\nprint(n)"
        ),
        "or instead of and": start + "while n % a != 0 and n % b != 0:\n    n += 1\nprint(n)",
        "divisible by the first number only": start + "while n % a != 0:\n    n += 1\nprint(n)",
        "stops one too late": start + "while n % a != 0 or n % b != 0:\n    n += 1\nprint(n + 1)",
        "joins the strings": "import sys\nprint(sys.argv[1] + sys.argv[2])",
        "the sum": "import sys\nprint(int(sys.argv[1]) + int(sys.argv[2]))",
        "a prompt on stdout": start + "while n % a or n % b:\n    n += 1\nprint('Result:', n)",
        "a wrong exit code": start + "while n % a or n % b:\n    n += 1\nprint(n)\nsys.exit(1)",
        "prints to stderr": start + "while n % a or n % b:\n    n += 1\nprint(n, file=sys.stderr)",
    }.items():
        _near_miss(machine, "divisible.py", body, why)


@pytest.mark.docker
def test_divisible_equally_correct_implementations_pass(machine):
    _alternative(
        machine, "divisible.py",
        "import sys\na = int(sys.argv[1])\nb = int(sys.argv[2])\nn = 1\nwhile not (n % a == 0 and n % b == 0):\n    n += 1\nprint(n)",
        "a while with a negated condition",
    )
    _alternative(
        machine, "divisible.py",
        "import sys\na, b = int(sys.argv[1]), int(sys.argv[2])\nn = max(a, b)\nwhile True:\n    if n % a == 0 and n % b == 0:\n        print(n)\n        break\n    n += 1",
        "a while True with break, starting at the larger number",
    )
    _alternative(
        machine, "divisible.py",
        "import math\nimport sys\nprint(math.lcm(int(sys.argv[1]), int(sys.argv[2])))",
        "math.lcm",
    )
    _alternative(
        machine, "divisible.py",
        "import sys\na, b = int(sys.argv[1]), int(sys.argv[2])\nfor n in range(1, a * b + 1):\n    if n % a == 0 and n % b == 0:\n        print(n)\n        break",
        "a for loop up to the product",
    )


# ---------------------------------------------------------------- docker: 04 fizz.txt


@pytest.mark.docker
def test_fizz_near_misses_fail_with_hints(machine):
    cases = {
        "only 29 lines (range(1, 30))": "\n".join(FIZZ_LINES[:29]) + "\n",
        "31 lines": FIZZ_TEXT + "31\n",
        "starts at 0": "FizzBuzz\n" + "".join(line + "\n" for line in FIZZ_LINES[:29]),
        "lower case": FIZZ_TEXT.replace("Fizz", "fizz").replace("Buzz", "buzz"),
        "FizzBuzz written as Fizz Buzz": FIZZ_TEXT.replace("FizzBuzz", "Fizz Buzz"),
        "everything on one line": " ".join(FIZZ_LINES) + "\n",
        "separated by commas": ",".join(FIZZ_LINES) + "\n",
        "an empty file": "",
        "numbers only": "".join(f"{i}\n" for i in range(1, 31)),
        "blank lines between the entries": "\n\n".join(FIZZ_LINES) + "\n",
    }
    for why, body in cases.items():
        _near_miss(machine, "fizz.txt", body, why, exact=True)


@pytest.mark.docker
def test_fizz_item_3_catches_the_classic_order_bug(machine):
    """Checking 3 before 15 prints Fizz on 15 and Buzz-less 30; the plain Fizz and Buzz lines are right."""
    lines = [("Fizz" if i % 3 == 0 else "Buzz" if i % 5 == 0 else str(i)) for i in range(1, 31)]
    _, parsed, failing = _near_miss(machine, "fizz.txt", "\n".join(lines) + "\n", "Fizz on 15 and 30", exact=True)
    assert failing == [3], f"only item 3 may fail, got {failing}"
    hint = parsed.items[3].hint or ""
    assert "FizzBuzz" in hint or "15" in hint, hint


@pytest.mark.docker
def test_fizz_item_2_catches_wrong_plain_lines(machine):
    lines = list(FIZZ_LINES)
    lines[6] = "Fizz"  # 7 is not a multiple of 3
    _, _, failing = _near_miss(machine, "fizz.txt", "\n".join(lines) + "\n", "Fizz on 7", exact=True)
    assert 2 in failing
    lines = list(FIZZ_LINES)
    lines[3] = "Buzz"  # 4 is not a multiple of 5
    _, _, failing = _near_miss(machine, "fizz.txt", "\n".join(lines) + "\n", "Buzz on 4", exact=True)
    assert 2 in failing


@pytest.mark.docker
def test_fizz_item_1_counts_the_lines(machine):
    _, _, failing = _near_miss(machine, "fizz.txt", "\n".join(FIZZ_LINES[:20]) + "\n", "20 lines", exact=True)
    assert 1 in failing


@pytest.mark.docker
def test_fizz_equally_correct_files_pass(machine):
    _alternative(machine, "fizz.txt", FIZZ_TEXT, "a trailing newline", exact=True)
    _alternative(machine, "fizz.txt", FIZZ_TEXT.rstrip("\n"), "no trailing newline", exact=True)
    task_id = "04-fizzbuzz"
    _setup(machine, task_id)
    code = (
        "with open('fizz.txt', 'w') as f:\n    for i in range(1, 31):\n"
        "        if i % 15 == 0:\n            f.write('FizzBuzz\\n')\n        elif i % 3 == 0:\n            f.write('Fizz\\n')\n"
        "        elif i % 5 == 0:\n            f.write('Buzz\\n')\n        else:\n            f.write(str(i) + '\\n')\n"
    )
    r = _student(machine, f"cd ~ && python3 -B - <<'EOS_683'\n{code}EOS_683\n")
    assert r.returncode == 0, r.stderr
    _assert_passing(machine, task_id, "a python loop")
    _setup(machine, task_id)
    shell = (
        "for i in $(seq 1 30); do if [ $((i % 15)) -eq 0 ]; then echo FizzBuzz; "
        "elif [ $((i % 3)) -eq 0 ]; then echo Fizz; elif [ $((i % 5)) -eq 0 ]; then echo Buzz; "
        "else echo $i; fi; done > ~/fizz.txt"
    )
    assert _student(machine, shell).returncode == 0
    _assert_passing(machine, task_id, "a shell loop")


@pytest.mark.docker
def test_fizz_symlink_fifo_and_huge_file_are_handled(machine):
    _setup(machine, "04-fizzbuzz")
    _student(machine, "ln -s /etc/passwd ~/fizz.txt")
    res, _, _ = _assert_failing_with_hints(machine, "04-fizzbuzz", "for a symlink to /etc/passwd")
    assert "root:" not in res.stdout
    _setup(machine, "04-fizzbuzz")
    _student(machine, "mkfifo ~/fizz.txt")
    _assert_failing_with_hints(machine, "04-fizzbuzz", "for a FIFO named fizz.txt")
    _setup(machine, "04-fizzbuzz")
    r = _student(machine, "head -c 60000000 /dev/zero | tr '\\0' x > ~/fizz.txt")
    assert r.returncode == 0, r.stderr
    _assert_failing_with_hints(machine, "04-fizzbuzz", "for a 60 MB file without newlines")
    _alive(machine)


# ---------------------------------------------------------------- docker: 06 countdown.py (the trap)


@pytest.mark.docker
def test_trap_the_naive_range_fails_and_the_hint_names_range(machine):
    naive = "import sys\nn = int(sys.argv[1])\nfor i in range(n, 1, -1):\n    print(i)\nprint('Liftoff!')"
    _, parsed, failing = _near_miss(machine, "countdown.py", naive, "range(N, 1, -1), the 1 is missing")
    assert 1 not in failing, "the file exists and runs; the trap shows in the numbers"
    assert 2 in failing, "the numbers N down to 1 are wrong"
    hint = (parsed.items[2].hint or "").lower()
    assert "range" in hint, f"the hint must name range: {hint!r}"
    assert re.search(r"stop|last|end|exclu|not included|never|\b1\b", hint), hint
    assert "range(n, 0, -1)" not in hint, "the hint names the trap but does not give the code"


@pytest.mark.docker
def test_trap_the_fixed_range_passes(machine):
    fixed = "import sys\nn = int(sys.argv[1])\nfor i in range(n, 0, -1):\n    print(i)\nprint('Liftoff!')"
    _alternative(machine, "countdown.py", fixed, "range(N, 0, -1)")
    res, _ = _check(machine, "06-countdown-trap")
    assert "FAIL" not in res.stdout


@pytest.mark.docker
def test_countdown_near_misses_fail_with_hints(machine):
    head = "import sys\nn = int(sys.argv[1])\n"
    for why, body in {
        "range(N, -1, -1) prints a 0": head + "for i in range(n, -1, -1):\n    print(i)\nprint('Liftoff!')",
        "no Liftoff": head + "for i in range(n, 0, -1):\n    print(i)",
        "Liftoff without the exclamation mark": head + "for i in range(n, 0, -1):\n    print(i)\nprint('Liftoff')",
        "lower case liftoff": head + "for i in range(n, 0, -1):\n    print(i)\nprint('liftoff!')",
        "Liftoff first": head + "print('Liftoff!')\nfor i in range(n, 0, -1):\n    print(i)",
        "counts up": head + "for i in range(1, n + 1):\n    print(i)\nprint('Liftoff!')",
        "everything on one line": head + "print(*range(n, 0, -1), 'Liftoff!')",
        "starts one too high": head + "for i in range(n + 1, 0, -1):\n    print(i)\nprint('Liftoff!')",
        "a fixed answer for 10": "for i in range(10, 0, -1):\n    print(i)\nprint('Liftoff!')",
        "ignores the argument and starts at 3": "for i in range(3, 0, -1):\n    print(i)\nprint('Liftoff!')",
        "stderr instead of stdout": head + "for i in range(n, 0, -1):\n    print(i, file=sys.stderr)\nprint('Liftoff!', file=sys.stderr)",
        "wrong exit code": head + "for i in range(n, 0, -1):\n    print(i)\nprint('Liftoff!')\nsys.exit(2)",
        "skips every second number": head + "for i in range(n, 0, -2):\n    print(i)\nprint('Liftoff!')",
        "Liftoff printed in every round": head + "for i in range(n, 0, -1):\n    print(i)\n    print('Liftoff!')",
    }.items():
        _near_miss(machine, "countdown.py", body, why)


@pytest.mark.docker
def test_countdown_equally_correct_implementations_pass(machine):
    _alternative(
        machine, "countdown.py",
        "import sys\nn = int(sys.argv[1])\nwhile n > 0:\n    print(n)\n    n -= 1\nprint('Liftoff!')",
        "a while loop",
    )
    _alternative(
        machine, "countdown.py",
        "import sys\nn = int(sys.argv[1])\nfor i in reversed(range(1, n + 1)):\n    print(i)\nprint('Liftoff!')",
        "reversed(range(1, n + 1))",
    )
    _alternative(
        machine, "countdown.py",
        "import sys\nn = int(sys.argv[1])\nfor i in range(n):\n    print(n - i)\nprint('Liftoff!')",
        "n - i",
    )
    _alternative(
        machine, "countdown.py",
        "import sys\nprint(*range(int(sys.argv[1]), 0, -1), 'Liftoff!', sep='\\n')",
        "print with sep",
    )
    _alternative(
        machine, "countdown.py",
        "import sys\nprint('\\n'.join(str(i) for i in range(int(sys.argv[1]), 0, -1)) + '\\nLiftoff!', end='')",
        "no trailing newline",
    )
