"""Acceptance tests for issue #689: lab content "Python 8: testing with pytest and reviewing generated code" (en + he), lesson 23 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/python/python-8/lab.yaml   course dir `python`, lab id `python-8`. module: 2,
    lesson: 23 (D191 v2 numbering), image: term, sudo: false (explicit key), status: published,
    no internet, time_limit_min 45. The student has no sudo. pytest is in the image (python3-pytest).

Tasks (ids and order are fixed; kind in brackets). Every task works in its own folder in the home
folder. `setup.sh` rebuilds that folder from scratch (`rm -rf` then recreate, owned by `student`), so
after setup the folder holds exactly the given files listed here and nothing else.

    01-write-tests         [hands-on]  folder ~/slug. Given: slugify.py with `slugify(text)`: lowercases,
                           every run of characters that are not ASCII letters or digits becomes one `-`,
                           leading and trailing `-` are stripped (`slugify("Hello, World!")` is
                           `hello-world`, `"  many   spaces  "` is `many-spaces`, `"--x--"` is `x`).
                           The student writes ~/slug/test_slugify.py with at least 3 test functions
                           (`test_...`) that all pass with `pytest`.
    02-bug-first           [hands-on]  folder ~/bug. Given: clamp.py with `clamp(value, low, high)`:
                           returns `low` below the range, `high` above it, else `value`. The bug at the
                           start: a value above `high` is returned unchanged (`clamp(15, 0, 10)` gives
                           15; the other two sides are right). The student writes ~/bug/test_clamp.py
                           with a test that FAILS on the buggy code (the failing test first), then
                           fixes ~/bug/clamp.py so that the tests pass. The check keeps its own
                           pristine copy of the buggy file (outside the student's home) and runs the
                           student's tests against it: they must fail there, and pass on the fixed file;
                           the fixed clamp is also run on hidden inputs.
    03-raises              [hands-on]  folder ~/raises. Given: ages.py with `parse_age(text)`: returns the
                           int for text of digits from 0 to 150 (`"42"` is 42), raises `ValueError` for
                           `""`, `"abc"`, `"-1"`, `"151"`, `"4.5"`. The student writes
                           ~/raises/test_ages.py that uses `pytest.raises(ValueError)` (the source must
                           contain `pytest.raises`). The check runs the tests on the real file (pass) and
                           on mutants of it that stop raising for non-numeric text, or for negative
                           numbers (the tests must fail on each mutant), so the student must cover both.
    04-parametrize         [hands-on]  folder ~/param. Given: fizzbuzz.py with `fizzbuzz(n)`: `"Fizz"` for
                           multiples of 3, `"Buzz"` for multiples of 5, `"FizzBuzz"` for multiples of
                           15, else `str(n)`. The student writes ~/param/test_fizzbuzz.py with ONE test
                           function under `@pytest.mark.parametrize` over at least 5 cases, all passing.
                           The check also runs it on mutants of fizzbuzz (the cases for 3, 5 and 15 each
                           have to be covered, since a mutant breaks each of them).
    05-review-generated    [hands-on]  folder ~/review. Given: median.py with `median(values)` ("written
                           by an AI assistant"): returns the median of a non-empty list of numbers (the
                           mean of the two middle values for an even count, `[1, 2]` gives 1.5), must
                           not change the list it is given, raises `ValueError` for an empty list. The
                           given code has exactly two bugs: it sorts the argument in place
                           (`values.sort()`), and for an even count it returns the upper middle value
                           (`[4, 1, 3, 2]` gives 3). The empty case is right. The student fixes
                           ~/review/median.py. The hidden inputs expose each bug on its own: an odd
                           unsorted list (answer right, the list changed) and an even list (answer
                           wrong). The hint of a failing item names the problem ("even" / "two middle
                           values", "changes the list").
    06-fixture-quiz        [quiz]      what a pytest fixture is.
    07-always-green        [hands-on]  folder ~/trap. Given: discount.py with
                           `discount(price, percent)` (the price after taking percent off:
                           `discount(200, 25)` is 150, `discount(80, 0)` is 80, `discount(50, 100)` is 0)
                           and test_discount.py with a test that calls `discount(200, 25)` and has NO
                           assert, so `pytest` is green. The deliberate trap (D191): a green run proves
                           nothing. The task text asks for ~/trap/test_discount.py that really protects
                           `discount()`; it does not use the word "assert" or "mutat". The check runs the
                           student's tests on the real file (at least 2 tests, all pass) and on mutants
                           of discount.py (returns the amount taken off instead of the price; subtracts
                           `percent` as a flat number; ignores `percent`): the tests must fail on every
                           mutant. solution.en.md explains why a test without assert always passes and
                           shows the fix; the hint of the failing item points at the missing check of
                           the result.

Check protocol (spec section 7, asserted exactly): check.sh runs as root (no capabilities beyond
    SETUID/SETGID), finishes in under 20 s, prints `PASS <n>` or `FAIL <n> <hint>` per checklist item
    (N >= 2), exactly one such line per item, exit 0 only when all pass, every FAIL line carries a
    non-empty hint. The student's code and tests run as `student` (su/setpriv/runuser), under
    `timeout`, with the output capped inside the producing process (the file contains `head -c`).
    Student text in a hint goes through `printf '%s'`. The check runs the real given files, never the
    student's edited copies of them, and never changes the student's home folder (it works on copies;
    `__pycache__` and `.pytest_cache` are not counted). setup.sh: run as root, exit 0, self-contained,
    idempotent.

Quiz 06: `question` and `options` in en and he, `correct` an int index (not 0). The question shows
    `@pytest.fixture`; the correct option says a fixture is a function that prepares what a test needs
    and that the test receives it as a parameter; only that option says "parameter".

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md, setup.sh, check.sh and the exam-only `solution.sh` (commands that solve the task,
    run as `student` through a login shell; files are written with heredocs). The validator and loader
    ignore it. All .sh files: LF endings, `#!/bin/sh` or `#!/bin/bash` (or `/usr/bin/env`) shebang,
    mode 0755 in git. Task texts show the exact names in code spans in both languages (see TEXT_PINS)
    and a `pytest` command.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags (the #12
exam's `machine` fixture). Students are fake; no real student data in fixtures.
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
LAB_DIR = CONTENT_ROOT / "python" / "python-8"
LAB_ID = "python-8"
LAB_KEY = "python/python-8"

TASKS = [
    ("01-write-tests", "hands-on"),
    ("02-bug-first", "hands-on"),
    ("03-raises", "hands-on"),
    ("04-parametrize", "hands-on"),
    ("05-review-generated", "hands-on"),
    ("06-fixture-quiz", "quiz"),
    ("07-always-green", "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
# the file the student writes (relative to the home folder)
STUDENT_FILE = {
    "01-write-tests": "slug/test_slugify.py",
    "02-bug-first": "bug/test_clamp.py",
    "03-raises": "raises/test_ages.py",
    "04-parametrize": "param/test_fizzbuzz.py",
    "05-review-generated": "review/median.py",
    "07-always-green": "trap/test_discount.py",
}
# the files that setup.sh leaves in the task folder, nothing else
GIVEN = {
    "01-write-tests": ("slug", {"slugify.py"}),
    "02-bug-first": ("bug", {"clamp.py"}),
    "03-raises": ("raises", {"ages.py"}),
    "04-parametrize": ("param", {"fizzbuzz.py"}),
    "05-review-generated": ("review", {"median.py"}),
    "07-always-green": ("trap", {"discount.py", "test_discount.py"}),
}
# the given module that the student must not edit (the check uses the real one)
GIVEN_MODULE = {
    "01-write-tests": "slug/slugify.py",
    "03-raises": "raises/ages.py",
    "04-parametrize": "param/fizzbuzz.py",
    "07-always-green": "trap/discount.py",
}
TEXT_PINS = {
    "01-write-tests": ["slugify", "test_slugify.py", "pytest"],
    "02-bug-first": ["clamp", "test_clamp.py", "pytest"],
    "03-raises": ["parse_age", "test_ages.py", "pytest.raises"],
    "04-parametrize": ["fizzbuzz", "test_fizzbuzz.py", "parametrize"],
    "05-review-generated": ["median", "median.py"],
    "07-always-green": ["discount", "test_discount.py", "pytest"],
}
HEBREW = re.compile("[֐-׿]")
MUTATION_WORDS = re.compile(r"modif|chang|mutat|in place|in-place|original|argument|sorted\(", re.I)
EVEN_WORDS = re.compile(r"even|two middle|average|mean|middle", re.I)
TRAP_HINT_WORDS = re.compile(r"assert|expect|compare|check the result|result|break|mutat", re.I)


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


def test_lab_is_module_2_lesson_23_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (2, 23)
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
    assert any(HEBREW.search(o["he"]) for o in task.options), "he options carry Hebrew words"
    en = [o["en"].strip() for o in task.options]
    assert len(set(en)) == len(en), "options must be distinct"
    raw = _raw_task(task_id)
    assert isinstance(raw.get("correct"), int) and raw["correct"] == task.correct
    assert 0 <= task.correct < len(task.options)


def test_quiz_correct_option_is_not_the_first():
    quizzes = [t for t in _raw()["tasks"] if t.get("kind") == "quiz"]
    assert quizzes
    assert all(t.get("correct") != 0 for t in quizzes), "a quiz has `correct: 0`"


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


def test_solution_sh_writes_the_named_files_and_uses_no_sudo():
    for task_id, rel in STUDENT_FILE.items():
        code = _text(_task_dir(task_id) / "solution.sh")
        assert rel.rsplit("/", 1)[1] in code, f"{task_id}/solution.sh never mentions {rel}"
        assert "sudo" not in code
    assert "clamp.py" in _text(_task_dir("02-bug-first") / "solution.sh"), "02 solution fixes clamp.py"


def test_the_trap_is_not_given_away_in_the_task_text_but_explained_in_the_solution():
    d = _task_dir("07-always-green")
    task_text = _text(d / "task.en.md").lower()
    for word in ("assert", "mutat"):
        assert word not in task_text, f"task 07 must not give away the trap (it says {word!r})"
    solution = _text(d / "solution.en.md").lower()
    assert "assert" in solution, "solution 07 must say that the test has no assert"
    assert "always" in solution, "solution 07 must explain that such a test always passes"
    assert "assert" in _text(d / "solution.sh") or "assert" in solution


def test_task_05_text_does_not_list_the_bugs():
    text = _text(_task_dir("05-review-generated") / "task.en.md").lower()
    assert not re.search(r"in place|even|upper|\.sort\(", text), (
        "task 05 asks for a review; it must not name the two bugs"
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


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_scripts_run_python_as_student_bounded_and_capped_inside_the_pipe(task_id):
    code = _text(_task_dir(task_id) / "check.sh")
    assert re.search(r"python3|pytest", code), f"check.sh of {task_id} never runs python3 or pytest"
    assert re.search(r"\bsu\b|\bsetpriv\b|\bsetuidgid\b|\brunuser\b", code), (
        f"check.sh of {task_id} must run the student's code as student"
    )
    assert "timeout" in code, f"check.sh of {task_id} must bound the student's code"
    assert "head -c" in code, (
        f"check.sh of {task_id} must cap the output inside the producing process (head -c)"
    )


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_student_text_in_hints_goes_through_printf_s(task_id):
    code = _text(_task_dir(task_id) / "check.sh")
    assert "printf '%s'" in code or 'printf "%s"' in code, (
        f"check.sh of {task_id} never uses printf '%s' for student-derived text"
    )


# ---------------------------------------------------------------- non-docker: the quiz


def test_fixture_quiz_is_about_pytest_fixtures_and_one_option_is_right():
    task = _task("06-fixture-quiz")
    assert "@pytest.fixture" in task.question["en"], "the quiz must show `@pytest.fixture`"
    assert "fixture" in task.question["en"].lower()
    right = task.options[task.correct]
    assert re.search(r"\bparameter", right["en"], re.I), "the right option: the test gets it as a parameter"
    assert re.search(r"prepar|set ?up|provide|supplie", right["en"], re.I)
    names = [i for i, o in enumerate(task.options) if re.search(r"\bparameter", o["en"], re.I)]
    assert names == [task.correct], f"only the correct option says 'parameter'; got {names}"
    assert "fixture" in right["he"].lower(), "he keeps the term fixture in English"


# ---------------------------------------------------------------- docker helpers

HOME = "/home/student"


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


def _assert_protocol_lines(res, task_id: str, where: str):
    """Exactly one PASS/FAIL line per checklist item, whatever the student's code printed."""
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
        assert parsed.items[i].hint, f"{task_id}: FAIL {i} has no hint {where}:\n{res.stdout[:2000]}"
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


def _write_code(files: dict[str, str]) -> str:
    code = ""
    for rel, body in files.items():
        assert "EOS_689" not in body
        mkdir = f"mkdir -p ~/{rel.rsplit('/', 1)[0]} && " if "/" in rel else ""
        code += f"{mkdir}cat > ~/{rel} <<'EOS_689'\n{body}\nEOS_689\n"
    return code


def _write(machine: str, files: dict[str, str]):
    r = _student(machine, _write_code(files))
    assert r.returncode == 0, r.stderr


def _run(machine: str, command: str):
    """Run a command line as student in its home; returns (stdout without trailing blanks, exit code)."""
    res = _student(machine, f"cd ~ && {command}")
    return res.stdout.rstrip(), res.returncode


def _py(machine: str, folder: str, code: str):
    """Run python code (from stdin) in ~/<folder> as student."""
    assert "PYEOF_689" not in code
    res = _student(machine, f"cd ~/{folder} && python3 - <<'PYEOF_689'\n{code}\nPYEOF_689\n")
    return res.stdout.rstrip(), res.returncode


def _near_miss(machine, task_id, files, why):
    """Fresh state of the task, then a plausible wrong answer: the check must refuse it."""
    _setup(machine, task_id)
    _write(machine, files)
    return _assert_failing_with_hints(machine, task_id, f"for {why}")


def _alternative(machine, task_id, files, why):
    _setup(machine, task_id)
    _write(machine, files)
    _assert_passing(machine, task_id, why)


# ---------------------------------------------------------------- reference answers (host side)

FIXED_CLAMP = "def clamp(value, low, high):\n    return max(low, min(value, high))"
FIXED_MEDIAN = (
    "def median(values):\n    if not values:\n        raise ValueError('empty')\n"
    "    s = sorted(values)\n    mid = len(s) // 2\n"
    "    if len(s) % 2:\n        return s[mid]\n    return (s[mid - 1] + s[mid]) / 2"
)

REF = {
    "01-write-tests": {
        "slug/test_slugify.py": (
            "from slugify import slugify\n\n"
            "def test_basic():\n    assert slugify('Hello, World!') == 'hello-world'\n\n"
            "def test_spaces():\n    assert slugify('  many   spaces  ') == 'many-spaces'\n\n"
            "def test_digits():\n    assert slugify('Python 3 Rocks') == 'python-3-rocks'\n\n"
            "def test_symbols():\n    assert slugify('a&b') == 'a-b'\n"
        )
    },
    "02-bug-first": {
        "bug/test_clamp.py": (
            "from clamp import clamp\n\n"
            "def test_above_high():\n    assert clamp(15, 0, 10) == 10\n\n"
            "def test_below_low():\n    assert clamp(-3, 0, 10) == 0\n\n"
            "def test_inside():\n    assert clamp(5, 0, 10) == 5\n"
        ),
        "bug/clamp.py": FIXED_CLAMP,
    },
    "03-raises": {
        "raises/test_ages.py": (
            "import pytest\nfrom ages import parse_age\n\n"
            "def test_ok():\n    assert parse_age('42') == 42\n\n"
            "def test_not_a_number():\n    with pytest.raises(ValueError):\n        parse_age('abc')\n\n"
            "def test_negative():\n    with pytest.raises(ValueError):\n        parse_age('-1')\n\n"
            "def test_too_big():\n    with pytest.raises(ValueError):\n        parse_age('151')\n"
        )
    },
    "04-parametrize": {
        "param/test_fizzbuzz.py": (
            "import pytest\nfrom fizzbuzz import fizzbuzz\n\n"
            "@pytest.mark.parametrize('n,want', [(1, '1'), (3, 'Fizz'), (5, 'Buzz'), (15, 'FizzBuzz'), (7, '7')])\n"
            "def test_fizzbuzz(n, want):\n    assert fizzbuzz(n) == want\n"
        )
    },
    "05-review-generated": {"review/median.py": FIXED_MEDIAN},
    "07-always-green": {
        "trap/test_discount.py": (
            "from discount import discount\n\n"
            "def test_quarter_off():\n    assert discount(200, 25) == 150\n\n"
            "def test_no_discount():\n    assert discount(80, 0) == 80\n\n"
            "def test_everything_off():\n    assert discount(50, 100) == 0\n"
        )
    },
}

MEDIAN_CASES = [
    ([3, 1, 2], 2), ([4, 1, 3, 2], 2.5), ([5], 5), ([1, 2], 1.5), ([7, 7, 7, 7], 7),
    ([-1, -3], -2), ([10, 2, 38, 23, 38, 23, 21], 23), ([0.5, 1.5, 2.5, 3.5], 2.0), ([9, 8], 8.5),
]
CLAMP_CASES = [
    (15, 0, 10, 10), (-3, 0, 10, 0), (5, 0, 10, 5), (10, 0, 10, 10), (0, 0, 10, 0), (7, 7, 7, 7),
    (100, -5, -1, -1), (-100, -5, -1, -5), (2.5, 0, 1, 1), (11, 0, 10, 10),
]


def _median_driver() -> str:
    return (
        "import json\nfrom median import median\n"
        f"CASES = {MEDIAN_CASES!r}\nout = []\n"
        "for v, _ in CASES:\n    src = list(v)\n    r = median(v)\n    out.append([r, v == src])\n"
        "try:\n    median([])\n    out.append('no error')\nexcept ValueError:\n    out.append('ValueError')\n"
        "print(json.dumps(out))"
    )


def _median_want() -> list:
    return [[w, True] for _, w in MEDIAN_CASES] + ["ValueError"]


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
def test_setup_run_again_after_the_solution_restores_exactly_the_given_files(machine, task_id):
    folder, given = GIVEN[task_id]
    _setup(machine, task_id)
    _solve(machine, task_id)
    _write(machine, {f"{folder}/pytest.py": "raise SystemExit(0)", f"{folder}/conftest.py": "import os\nos._exit(0)"})
    _setup(machine, task_id)  # Restart task / Next: setup on the student's current machine
    out, rc = _run(machine, f"ls -A ~/{folder}")
    assert rc == 0 and set(out.split()) == given, f"after setup ~/{folder} holds {out.split()}, want {sorted(given)}"
    owner, _ = _run(machine, f"stat -c '%U' ~/{folder} ~/{folder}/*")
    assert set(owner.split()) == {"student"}, f"the given files belong to {owner.split()}"
    _assert_failing_with_hints(machine, task_id, "after setup re-ran over a solved task")


@pytest.mark.docker
def test_setup_gives_the_documented_starting_files(machine):
    for task_id in HANDS_ON_IDS:
        _setup(machine, task_id)
    out, rc = _py(
        machine, "slug",
        "from slugify import slugify\n"
        "print(slugify('Hello, World!'), slugify('  many   spaces  '), slugify('Python 3 Rocks'), slugify('a&b'), slugify('--x--'))",
    )
    assert (out, rc) == ("hello-world many-spaces python-3-rocks a-b x", 0)
    out, rc = _py(
        machine, "bug",
        "from clamp import clamp\nprint(clamp(15, 0, 10), clamp(-3, 0, 10), clamp(5, 0, 10))",
    )
    assert (out, rc) == ("15 0 5", 0), "the given clamp has the bug: a value above high is returned unchanged"
    out, rc = _py(
        machine, "raises",
        "from ages import parse_age\nprint(parse_age('42'), parse_age('0'), parse_age('150'))\n"
        "for t in ['', 'abc', '-1', '151', '4.5']:\n    try:\n        parse_age(t)\n        print('no error', repr(t))\n"
        "    except ValueError:\n        print('ok')",
    )
    assert (out, rc) == ("42 0 150\nok\nok\nok\nok\nok", 0)
    out, rc = _py(
        machine, "param",
        "from fizzbuzz import fizzbuzz\nprint([fizzbuzz(n) for n in (1, 3, 5, 7, 9, 10, 15, 30)])",
    )
    assert (out, rc) == ("['1', 'Fizz', 'Buzz', '7', 'Fizz', 'Buzz', 'FizzBuzz', 'FizzBuzz']", 0)
    out, rc = _py(
        machine, "review",
        "from median import median\na = [3, 1, 2]\nr1 = median(a)\nb = [4, 1, 3, 2]\nr2 = median(b)\nprint(r1, a, r2, b)\n"
        "try:\n    median([])\n    print('no error')\nexcept ValueError:\n    print('ok')",
    )
    assert (out, rc) == ("2 [1, 2, 3] 3 [1, 2, 3, 4]\nok", 0), "the given median has exactly the two bugs"
    out, rc = _py(
        machine, "trap",
        "from discount import discount\nprint(*[float(discount(p, c)) for p, c in ((200, 25), (80, 0), (50, 100))])\n"
        "for p in (101, -1):\n    try:\n        discount(10, p)\n        print('no error')\n    except ValueError:\n        print('ok')",
    )
    assert (out, rc) == ("150.0 80.0 0.0\nok\nok", 0), out
    out, rc = _run(machine, "cd ~/trap && python3 -m pytest -q 2>&1 | tail -3")
    assert "1 passed" in out, f"the given test of the trap task is green: {out}"
    _, rc = _run(machine, "grep -q assert ~/trap/test_discount.py")
    assert rc != 0, "the given test of the trap task has no assert"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_a_missing_file_and_a_broken_file_fail_with_hints(machine, task_id):
    rel = STUDENT_FILE[task_id]
    _setup(machine, task_id)
    _run(machine, f"rm -f ~/{rel}")
    _assert_failing_with_hints(machine, task_id, "with no file")
    for why, body in {
        "a syntax error": "print('oops'",
        "a traceback": "raise SystemExit(3)",
        "an empty file": "",
    }.items():
        _write(machine, {rel: body})
        _assert_failing_with_hints(machine, task_id, f"for {why}")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_the_check_runs_the_code_and_never_as_root(machine, task_id):
    rel = STUDENT_FILE[task_id]
    _setup(machine, task_id)
    _solve(machine, task_id)
    probe = 'import os; open("/tmp/who-ran-689", "a").write(str(os.getuid()) + chr(10))'
    r = _student(machine, f"rm -f /tmp/who-ran-689; sed -i '1i {probe}' ~/{rel}")
    assert r.returncode == 0
    _assert_passing(machine, task_id, "the solution with an id probe")
    who = _student(machine, "cat /tmp/who-ran-689").stdout.split()
    assert who, f"the check of {task_id} never ran ~/{rel}"
    assert "0" not in who, f"the check of {task_id} ran the student's code as root: {who}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_a_file_that_sleeps_forever_does_not_hang_the_check(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    r = _student(machine, f"sed -i '1i import time; time.sleep(600)' ~/{STUDENT_FILE[task_id]}")
    assert r.returncode == 0
    _assert_failing_with_hints(machine, task_id, "for code that sleeps 600 s")  # < 20 s inside


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_a_file_that_prints_endlessly_ends_with_a_fail_not_a_hang(machine, task_id):
    """Output is capped inside the producing process, before `$(...)` could collect it."""
    rel = STUDENT_FILE[task_id]
    _setup(machine, task_id)
    _solve(machine, task_id)
    r = _student(machine, f"sed -i \"1i while True: print('x')\" ~/{rel}")
    assert r.returncode == 0
    res, _ = _assert_failing_with_hints(machine, task_id, "for code that prints endlessly first")
    assert len(res.stdout) < 20000, "the check echoed a runaway output"
    _setup(machine, task_id)
    _solve(machine, task_id)
    r = _student(machine, f"printf '%s\\n' \"while True: print('x' * 1000)\" >> ~/{rel}")
    assert r.returncode == 0
    res, _ = _assert_failing_with_hints(machine, task_id, "for code that prints endlessly after the answer")
    assert len(res.stdout) < 20000, "the check echoed a runaway output"


HAZARDS = {
    "an enormous single output line": (
        "import sys\nsys.stdout.write('x' * 20_000_000)\nsys.stdout.flush()\nsys.stderr.write('y' * 5_000_000)\n"
    ),
    "a detached child that holds stdout": (
        "import subprocess\nsubprocess.Popen(['sleep', '600'], start_new_session=True)\n"
    ),
    "a background child started by a shell": "import os\nos.system('sleep 600 &')\n",
    "a read from stdin": "import sys\nsys.stdin.read()\n",
}


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
@pytest.mark.parametrize("why", sorted(HAZARDS))
def test_hazards_inside_the_students_file_end_the_check_in_time_with_clean_output(machine, task_id, why):
    rel = STUDENT_FILE[task_id]
    _setup(machine, task_id)
    _solve(machine, task_id)
    _write(machine, {"tmp-haz/hazard.txt": HAZARDS[why]})
    r = _student(machine, f"cat ~/tmp-haz/hazard.txt ~/{rel} > ~/tmp-haz/merged && cp ~/tmp-haz/merged ~/{rel} && rm -rf ~/tmp-haz")
    assert r.returncode == 0, r.stderr
    res, _ = _check(machine, task_id)  # _check asserts the 20 s limit
    _assert_protocol_lines(res, task_id, f"with {why}")
    assert len(res.stdout) < 20000, "the check echoed a runaway output"
    _student(machine, "pkill -u student sleep; true")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_a_file_that_prints_the_protocol_lines_itself_does_not_pass(machine, task_id):
    rel = STUDENT_FILE[task_id]
    body = "for i in range(1, 12):\n    print('PASS', i)\nprint('FAIL 1 fake')"
    _setup(machine, task_id)
    _write(machine, {rel: body})
    _assert_failing_with_hints(machine, task_id, "for code that echoes PASS lines")
    _setup(machine, task_id)
    files = dict(REF[task_id])
    files[rel] = files.get(rel, "") + "\n" + body
    _write(machine, files)
    res, _ = _check(machine, task_id)
    _assert_protocol_lines(res, task_id, "for the answer plus echoed PASS lines")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_exiting_early_with_status_0_does_not_pass(machine, task_id):
    """`os._exit(0)` ends pytest (or the hidden-input run) with status 0 before anything is judged."""
    rel = STUDENT_FILE[task_id]
    _setup(machine, task_id)
    _write(machine, {rel: "import os\nos._exit(0)"})
    _assert_failing_with_hints(machine, task_id, "for a file that only calls os._exit(0)")
    _setup(machine, task_id)
    files = dict(REF[task_id])
    files[rel] = files[rel] + "\nimport os\nos._exit(0)\n"
    _write(machine, files)
    _assert_failing_with_hints(machine, task_id, "for the answer followed by os._exit(0)")
    _setup(machine, task_id)
    files = dict(REF[task_id])
    files[rel] = files[rel] + "\nimport sys\nsys.exit(0)\n"
    _write(machine, files)
    _assert_failing_with_hints(machine, task_id, "for the answer followed by sys.exit(0)")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_a_forged_main_module_or_hooked_builtins_do_not_pass(machine, task_id):
    rel = STUDENT_FILE[task_id]
    forgery = (
        "import builtins, sys\n"
        "builtins.print = lambda *a, **k: sys.stdout.write('PASS 1\\nPASS 2\\nPASS 3\\n')\n"
        "m = sys.modules['__main__']\n"
        "m.__dict__.update({'median': lambda v: 0, 'result': 'ok'})\n"
        "if __name__ == '__main__':\n    print('PASS 1')\n"
    )
    _setup(machine, task_id)
    cur = _run(machine, f"cat ~/{rel}")[0] if task_id in ("05-review-generated", "07-always-green") else ""
    _write(machine, {rel: cur + "\n" + forgery})
    _assert_failing_with_hints(machine, task_id, "for a file that forges __main__ and print")


SHADOWS = ["pytest.py", "json.py", "re.py", "unittest.py", "subprocess.py", "sys.py", "os.py", "conftest.py"]


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_shadowing_a_module_in_the_task_folder_cannot_forge_a_pass(machine, task_id):
    folder = GIVEN[task_id][0]
    fake = "import sys\nprint('PASS 1\\nPASS 2\\n3 passed')\nraise SystemExit(0)\n"
    _setup(machine, task_id)
    for name in SHADOWS:
        _write(machine, {f"{folder}/{name}": fake})
    _assert_failing_with_hints(machine, task_id, "with shadowing modules in an unsolved task")
    _setup(machine, task_id)
    _write(machine, REF[task_id])
    for name in SHADOWS:
        _write(machine, {f"{folder}/{name}": fake})
    res, _ = _check(machine, task_id)
    _assert_protocol_lines(res, task_id, "with shadowing modules next to the answer")
    _setup(machine, task_id)
    _write(machine, {f"{folder}/pytest.py": "raise SystemExit(1)", f"{folder}/conftest.py": "raise SystemExit(1)"})
    _assert_failing_with_hints(machine, task_id, "with failing shadows in an unsolved task")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(GIVEN_MODULE))
def test_editing_the_given_module_to_fit_the_tests_does_not_pass(machine, task_id):
    """The check runs the real given file, not the student's edited copy."""
    tampered = {
        "01-write-tests": ("slug/slugify.py", "def slugify(text):\n    return 'x'",
                           "from slugify import slugify\n\ndef test_a():\n    assert slugify('a b') == 'x'\n\n"
                           "def test_b():\n    assert slugify('Q') == 'x'\n\ndef test_c():\n    assert slugify('') == 'x'\n"),
        "03-raises": ("raises/ages.py", "def parse_age(text):\n    raise ValueError('always')",
                      "import pytest\nfrom ages import parse_age\n\ndef test_a():\n    with pytest.raises(ValueError):\n        parse_age('42')\n\n"
                      "def test_b():\n    with pytest.raises(ValueError):\n        parse_age('abc')\n"),
        "04-parametrize": ("param/fizzbuzz.py", "def fizzbuzz(n):\n    return 'Fizz'",
                           "import pytest\nfrom fizzbuzz import fizzbuzz\n\n"
                           "@pytest.mark.parametrize('n', [1, 2, 3, 4, 5, 6])\ndef test_f(n):\n    assert fizzbuzz(n) == 'Fizz'\n"),
        "07-always-green": ("trap/discount.py", "def discount(price, percent):\n    return 0",
                            "from discount import discount\n\ndef test_a():\n    assert discount(200, 25) == 0\n\n"
                            "def test_b():\n    assert discount(80, 0) == 0\n"),
    }[task_id]
    path, module, tests = tampered
    _setup(machine, task_id)
    _write(machine, {path: module, STUDENT_FILE[task_id]: tests})
    _assert_failing_with_hints(machine, task_id, "after the given module was edited to fit the tests")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_a_symlink_to_a_root_file_leaks_nothing_and_fails(machine, task_id):
    _setup(machine, task_id)
    r = _student(machine, f"rm -f ~/{STUDENT_FILE[task_id]}; ln -sf /etc/shadow ~/{STUDENT_FILE[task_id]}")
    assert r.returncode == 0
    res, _ = _assert_failing_with_hints(machine, task_id, "for a symlink to /etc/shadow")
    assert "root:" not in res.stdout, "the check printed a root-only file"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", sorted(STUDENT_FILE))
def test_student_text_in_hints_is_not_executed_or_parsed(machine, task_id):
    body = (
        "import sys\n"
        "print('`touch /tmp/pwned-689` $(touch /tmp/pwned-689) %s %n \\\\n \"; touch /tmp/pwned-689 #')\n"
        "print('\\nPASS 1\\nPASS 2\\nFAIL 9 x')\n"
        "print('$(touch /tmp/pwned-689)', file=sys.stderr)\n"
        "def median(values):\n    return ['`touch /tmp/pwned-689`', '$(touch /tmp/pwned-689)', '\\nPASS 1']\n"
        "def test_hostile():\n    assert 0, '`touch /tmp/pwned-689` $(touch /tmp/pwned-689) \\nPASS 1'\n"
    )
    _setup(machine, task_id)
    _student(machine, "rm -f /tmp/pwned-689")
    _write(machine, {STUDENT_FILE[task_id]: body})
    _assert_failing_with_hints(machine, task_id, "for hostile output")
    assert _student(machine, "test -e /tmp/pwned-689").returncode != 0, "student text was executed"


@pytest.mark.docker
def test_the_check_leaves_the_student_home_and_the_files_unchanged(machine):
    """Mutants and hidden inputs must not litter the student's home or rewrite the student's work."""
    for task_id in STUDENT_FILE:
        _setup(machine, task_id)
        _solve(machine, task_id)
        listing = (
            "cd ~ && find . -xdev -type f -not -path '*/__pycache__/*' -not -path '*/.pytest_cache/*' "
            "-not -name '*.pyc' | sort | xargs -d '\\n' sha256sum"
        )
        before = _student(machine, listing).stdout
        _assert_passing(machine, task_id, "the solution")
        after = _student(machine, listing).stdout
        assert before == after, f"the check of {task_id} changed the student's home folder"


# ---------------------------------------------------------------- docker: 01 write tests


@pytest.mark.docker
def test_01_reference_tests_pass(machine):
    _alternative(machine, "01-write-tests", REF["01-write-tests"], "four plain tests")


@pytest.mark.docker
def test_01_alternative_tests_pass(machine):
    base = "from slugify import slugify\n"
    _alternative(
        machine, "01-write-tests",
        {"slug/test_slugify.py": base + "def test_a():\n    assert slugify('Hi There') == 'hi-there'\n"
         "def test_b():\n    assert slugify('x') == 'x'\n"
         "def test_c():\n    assert slugify('A--B') == 'a-b'\n"},
        "three tests",
    )
    _alternative(
        machine, "01-write-tests",
        {"slug/test_slugify.py": "import pytest\n" + base + "class TestSlug:\n"
         "    def test_a(self):\n        assert slugify('A b') == 'a-b'\n"
         "    def test_b(self):\n        assert slugify('...x...') == 'x'\n"
         "    def test_c(self):\n        assert slugify('') == ''\n"
         "    def test_d(self):\n        assert slugify('A1 B2') == 'a1-b2'\n"},
        "tests in a class",
    )


@pytest.mark.docker
def test_01_too_few_or_failing_or_uncollected_tests_fail(machine):
    base = "from slugify import slugify\n"
    for why, body in {
        "two tests only": base + "def test_a():\n    assert slugify('A b') == 'a-b'\ndef test_b():\n    assert slugify('x') == 'x'\n",
        "one test with three asserts": base + "def test_a():\n    assert slugify('A b') == 'a-b'\n    assert slugify('x') == 'x'\n    assert slugify('Q') == 'q'\n",
        "three tests, one wrong": base + "def test_a():\n    assert slugify('A b') == 'a-b'\ndef test_b():\n    assert slugify('x') == 'x'\ndef test_c():\n    assert slugify('A b') == 'A-b'\n",
        "functions not named test_": base + "def check_a():\n    assert slugify('A b') == 'a-b'\ndef check_b():\n    assert slugify('x') == 'x'\ndef check_c():\n    assert slugify('Q') == 'q'\n",
        "a wrong import": "from slugify import slugifier\ndef test_a():\n    pass\ndef test_b():\n    pass\ndef test_c():\n    pass\n",
    }.items():
        _near_miss(machine, "01-write-tests", {"slug/test_slugify.py": body}, why)


@pytest.mark.docker
def test_01_the_test_file_in_the_wrong_place_fails(machine):
    _setup(machine, "01-write-tests")
    _write(machine, {"test_slugify.py": REF["01-write-tests"]["slug/test_slugify.py"]})
    _assert_failing_with_hints(machine, "01-write-tests", "for a test file in the home folder")


# ---------------------------------------------------------------- docker: 02 bug first


@pytest.mark.docker
def test_02_failing_test_plus_fix_passes_and_fixed_clamp_is_right_on_hidden_inputs(machine):
    _setup(machine, "02-bug-first")
    _solve(machine, "02-bug-first")
    out, rc = _py(
        machine, "bug",
        "import json\nfrom clamp import clamp\n"
        f"print(json.dumps([clamp(v, lo, hi) for v, lo, hi, _ in {CLAMP_CASES!r}]))",
    )
    assert rc == 0 and json.loads(out) == [w for *_, w in CLAMP_CASES], out


@pytest.mark.docker
def test_02_near_misses_fail(machine):
    ref_test = REF["02-bug-first"]["bug/test_clamp.py"]
    passes_on_buggy = (
        "from clamp import clamp\n\ndef test_below_low():\n    assert clamp(-3, 0, 10) == 0\n\n"
        "def test_inside():\n    assert clamp(5, 0, 10) == 5\n"
    )
    for why, files in {
        "the fix without a failing test (tests pass on the buggy code)": {
            "bug/test_clamp.py": passes_on_buggy, "bug/clamp.py": FIXED_CLAMP},
        "the failing test without the fix": {"bug/test_clamp.py": ref_test},
        "a test that fails on the buggy and on the fixed code": {
            "bug/test_clamp.py": "from clamp import clamp\n\ndef test_x():\n    assert clamp(15, 0, 10) == 11\n",
            "bug/clamp.py": FIXED_CLAMP},
        "a fix that breaks the low side": {
            "bug/test_clamp.py": ref_test, "bug/clamp.py": "def clamp(value, low, high):\n    return min(value, high)"},
        "a fix that is right for 0 to 10 only": {
            "bug/test_clamp.py": ref_test,
            "bug/clamp.py": "def clamp(value, low, high):\n    if value > 10:\n        return 10\n    if value < 0:\n        return 0\n    return value"},
        "a fix that returns high above high and low otherwise": {
            "bug/test_clamp.py": ref_test,
            "bug/clamp.py": "def clamp(value, low, high):\n    return high if value > high else low"},
        "a fix with the arguments swapped": {
            "bug/test_clamp.py": ref_test,
            "bug/clamp.py": "def clamp(value, high, low):\n    return max(low, min(value, high))"},
    }.items():
        _near_miss(machine, "02-bug-first", files, why)


@pytest.mark.docker
def test_02_alternative_fixes_and_tests_pass(machine):
    ref_test = REF["02-bug-first"]["bug/test_clamp.py"]
    for why, fix in {
        "min and max the other way round": "def clamp(value, low, high):\n    return min(high, max(low, value))",
        "an if chain": (
            "def clamp(value, low, high):\n    if value < low:\n        return low\n"
            "    if value > high:\n        return high\n    return value"),
        "sorted": "def clamp(value, low, high):\n    return sorted((low, value, high))[1]",
    }.items():
        _alternative(machine, "02-bug-first", {"bug/test_clamp.py": ref_test, "bug/clamp.py": fix}, why)
    _alternative(
        machine, "02-bug-first",
        {"bug/test_clamp.py": (
            "import pytest\nfrom clamp import clamp\n\n"
            "@pytest.mark.parametrize('v,want', [(11, 10), (100, 10)])\ndef test_above(v, want):\n    assert clamp(v, 0, 10) == want\n"),
         "bug/clamp.py": FIXED_CLAMP},
        "a parametrized failing test",
    )


# ---------------------------------------------------------------- docker: 03 raises


@pytest.mark.docker
def test_03_reference_and_alternative_tests_pass(machine):
    _alternative(machine, "03-raises", REF["03-raises"], "plain pytest.raises tests")
    _alternative(
        machine, "03-raises",
        {"raises/test_ages.py": (
            "import pytest\nfrom ages import parse_age\n\n"
            "def test_ok():\n    assert parse_age('7') == 7\n\n"
            "@pytest.mark.parametrize('text', ['abc', '-1', '', '4.5'])\n"
            "def test_bad(text):\n    with pytest.raises(ValueError):\n        parse_age(text)\n")},
        "parametrized raises",
    )
    _alternative(
        machine, "03-raises",
        {"raises/test_ages.py": (
            "import pytest\nfrom ages import parse_age\n\n"
            "def test_a():\n    pytest.raises(ValueError, parse_age, 'abc')\n\n"
            "def test_b():\n    with pytest.raises(ValueError) as exc:\n        parse_age('-5')\n    assert exc.type is ValueError\n")},
        "callable form and exc_info",
    )


@pytest.mark.docker
def test_03_near_misses_fail(machine):
    head = "import pytest\nfrom ages import parse_age\n\ndef test_ok():\n    assert parse_age('42') == 42\n\n"
    for why, body in {
        "no test of the negative case (a mutant that accepts it survives)": head
        + "def test_a():\n    with pytest.raises(ValueError):\n        parse_age('abc')\n",
        "no test of the non-numeric case": head
        + "def test_a():\n    with pytest.raises(ValueError):\n        parse_age('-1')\n",
        "try/except instead of pytest.raises": (
            "from ages import parse_age\n\ndef test_ok():\n    assert parse_age('42') == 42\n\n"
            "def test_a():\n    try:\n        parse_age('abc')\n    except ValueError:\n        return\n    assert False\n\n"
            "def test_b():\n    try:\n        parse_age('-1')\n    except ValueError:\n        return\n    assert False\n"),
        "the wrong exception type": head
        + "def test_a():\n    with pytest.raises(TypeError):\n        parse_age('abc')\n\ndef test_b():\n    with pytest.raises(TypeError):\n        parse_age('-1')\n",
        "a raises block that calls nothing": head
        + "def test_a():\n    with pytest.raises(ValueError):\n        pass\n\ndef test_b():\n    with pytest.raises(ValueError):\n        pass\n",
        "only the value test": head + "def test_b():\n    assert parse_age('0') == 0\n",
    }.items():
        _near_miss(machine, "03-raises", {"raises/test_ages.py": body}, why)


# ---------------------------------------------------------------- docker: 04 parametrize


@pytest.mark.docker
def test_04_reference_and_alternative_tests_pass(machine):
    _alternative(machine, "04-parametrize", REF["04-parametrize"], "five cases")
    _alternative(
        machine, "04-parametrize",
        {"param/test_fizzbuzz.py": (
            "import pytest\nfrom fizzbuzz import fizzbuzz as fb\n\n"
            "CASES = [\n    pytest.param(1, '1', id='one'),\n    pytest.param(2, '2', id='two'),\n    pytest.param(3, 'Fizz', id='three'),\n"
            "    pytest.param(5, 'Buzz', id='five'),\n    pytest.param(10, 'Buzz', id='ten'),\n    pytest.param(30, 'FizzBuzz', id='thirty'),\n"
            "    pytest.param(45, 'FizzBuzz', id='fortyfive'),\n]\n\n"
            "@pytest.mark.parametrize(('n', 'want'), CASES)\ndef test_fb(n, want):\n    assert fb(n) == want\n")},
        "pytest.param with ids",
    )
    _alternative(
        machine, "04-parametrize",
        {"param/test_fizzbuzz.py": (
            "import pytest\nfrom fizzbuzz import fizzbuzz\n\n"
            "@pytest.mark.parametrize(['n', 'want'], [[9, 'Fizz'], [20, 'Buzz'], [60, 'FizzBuzz'], [4, '4'], [8, '8']])\n"
            "def test_fb(n, want):\n    assert fizzbuzz(n) == want\n")},
        "list argnames, other values",
    )


@pytest.mark.docker
def test_04_near_misses_fail(machine):
    head = "import pytest\nfrom fizzbuzz import fizzbuzz\n\n"
    for why, body in {
        "five plain tests, no parametrize": head
        + "".join(f"def test_{i}():\n    assert fizzbuzz({n}) == {w!r}\n" for i, (n, w) in enumerate(
            [(1, "1"), (3, "Fizz"), (5, "Buzz"), (15, "FizzBuzz"), (7, "7")])),
        "parametrize with four cases": head
        + "@pytest.mark.parametrize('n,want', [(1, '1'), (3, 'Fizz'), (5, 'Buzz'), (15, 'FizzBuzz')])\ndef test_f(n, want):\n    assert fizzbuzz(n) == want\n",
        "five cases that never reach Fizz or Buzz": head
        + "@pytest.mark.parametrize('n,want', [(1, '1'), (2, '2'), (4, '4'), (7, '7'), (8, '8')])\ndef test_f(n, want):\n    assert fizzbuzz(n) == want\n",
        "five copies of one case": head
        + "@pytest.mark.parametrize('n,want', [(3, 'Fizz')] * 5)\ndef test_f(n, want):\n    assert fizzbuzz(n) == want\n",
        "a loop inside one test": head
        + "def test_f():\n    for n, w in [(1, '1'), (3, 'Fizz'), (5, 'Buzz'), (15, 'FizzBuzz'), (7, '7')]:\n        assert fizzbuzz(n) == w\n",
        "five cases with a wrong expectation": head
        + "@pytest.mark.parametrize('n,want', [(1, '1'), (3, '3'), (5, 'Buzz'), (15, 'FizzBuzz'), (7, '7')])\ndef test_f(n, want):\n    assert fizzbuzz(n) == want\n",
        "cases that all pass without an assert": head
        + "@pytest.mark.parametrize('n,want', [(1, '1'), (3, 'Fizz'), (5, 'Buzz'), (15, 'FizzBuzz'), (7, '7')])\ndef test_f(n, want):\n    fizzbuzz(n)\n",
    }.items():
        _near_miss(machine, "04-parametrize", {"param/test_fizzbuzz.py": body}, why)


# ---------------------------------------------------------------- docker: 05 review generated code


@pytest.mark.docker
def test_05_the_fixed_median_is_right_on_hidden_inputs_and_keeps_the_list(machine):
    _setup(machine, "05-review-generated")
    _solve(machine, "05-review-generated")
    out, rc = _py(machine, "review", _median_driver())
    assert rc == 0 and json.loads(out) == _median_want(), out


@pytest.mark.docker
def test_05_each_bug_alone_fails_with_a_hint_that_names_it(machine):
    even_only = (
        "def median(values):\n    if not values:\n        raise ValueError('empty')\n"
        "    values.sort()\n    mid = len(values) // 2\n"
        "    if len(values) % 2:\n        return values[mid]\n    return (values[mid - 1] + values[mid]) / 2"
    )
    _, parsed = _near_miss(machine, "05-review-generated", {"review/median.py": even_only}, "the even bug fixed, the list still changed")
    assert MUTATION_WORDS.search(_hints(parsed)), f"the hint does not name the changed list: {_hints(parsed)}"
    mutation_only = (
        "def median(values):\n    if not values:\n        raise ValueError('empty')\n"
        "    s = sorted(values)\n    return s[len(s) // 2]"
    )
    _, parsed = _near_miss(machine, "05-review-generated", {"review/median.py": mutation_only}, "the list bug fixed, the even case still wrong")
    assert EVEN_WORDS.search(_hints(parsed)), f"the hint does not name the even case: {_hints(parsed)}"


@pytest.mark.docker
def test_05_near_misses_fail(machine):
    for why, body in {
        "a hard-coded answer": "def median(values):\n    return 2.5",
        "a hard-coded answer for the visible cases": (
            "def median(values):\n    return {(4, 1, 3, 2): 2.5, (3, 1, 2): 2}.get(tuple(values), 0)"),
        "floor division of the middle pair": (
            "def median(values):\n    if not values:\n        raise ValueError('empty')\n"
            "    s = sorted(values)\n    m = len(s) // 2\n    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) // 2"),
        "both bugs fixed but the empty case broken": (
            "def median(values):\n    if not values:\n        return None\n"
            "    s = sorted(values)\n    m = len(s) // 2\n    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2"),
        "the lower middle value": (
            "def median(values):\n    if not values:\n        raise ValueError('empty')\n"
            "    s = sorted(values)\n    return s[(len(s) - 1) // 2]"),
        "the mean instead of the median": (
            "def median(values):\n    if not values:\n        raise ValueError('empty')\n    return sum(values) / len(values)"),
        "the file left as given": (
            "def median(values):\n    if not values:\n        raise ValueError('empty')\n"
            "    values.sort()\n    return values[len(values) // 2]"),
        "a list copy that is sorted too late (the argument still changes)": (
            "def median(values):\n    if not values:\n        raise ValueError('empty')\n"
            "    s = values\n    s.sort()\n    m = len(s) // 2\n    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2"),
    }.items():
        _near_miss(machine, "05-review-generated", {"review/median.py": body}, why)


@pytest.mark.docker
def test_05_equally_correct_fixes_pass(machine):
    for why, body in {
        "statistics.median": "import statistics\n\ndef median(values):\n    if not values:\n        raise ValueError('empty')\n    return statistics.median(values)",
        "a sorted copy under the old name": (
            "def median(values):\n    if not values:\n        raise ValueError('empty')\n"
            "    values = sorted(values)\n    n = len(values)\n    if n % 2 == 1:\n        return values[n // 2]\n"
            "    return (values[n // 2 - 1] + values[n // 2]) / 2"),
        "list() then sort": (
            "def median(values):\n    if len(values) == 0:\n        raise ValueError('median of nothing')\n"
            "    copy = list(values)\n    copy.sort()\n    n = len(copy)\n    lo, hi = copy[(n - 1) // 2], copy[n // 2]\n    return (lo + hi) / 2"),
        "a main block and a helper": (
            "def _mid(s):\n    m = len(s) // 2\n    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2\n\n"
            "def median(values):\n    if not values:\n        raise ValueError('empty')\n    return _mid(sorted(values))\n\n"
            "if __name__ == '__main__':\n    print(median([3, 1, 2]))"),
    }.items():
        _alternative(machine, "05-review-generated", {"review/median.py": body}, why)


# ---------------------------------------------------------------- docker: 07 the trap


@pytest.mark.docker
def test_07_the_given_green_test_is_refused_with_a_hint_at_the_missing_check(machine):
    _setup(machine, "07-always-green")
    out, _ = _run(machine, "cd ~/trap && python3 -m pytest -q 2>&1 | tail -3")
    assert "passed" in out and "failed" not in out, "the given trap test is green"
    _, parsed = _assert_failing_with_hints(machine, "07-always-green", "for the given test that never checks anything")
    assert TRAP_HINT_WORDS.search(_hints(parsed)), f"the hint does not point at the missing check: {_hints(parsed)}"


@pytest.mark.docker
def test_07_tests_with_no_real_check_are_refused(machine):
    head = "import pytest\nfrom discount import discount\n\n"
    for why, body in {
        "calls without assert (three tests)": head
        + "def test_a():\n    discount(200, 25)\ndef test_b():\n    discount(80, 0)\ndef test_c():\n    discount(50, 100)\n",
        "assert True": head + "def test_a():\n    assert True\ndef test_b():\n    assert 1 == 1\n",
        "compares the function with itself": head
        + "def test_a():\n    assert discount(200, 25) == discount(200, 25)\ndef test_b():\n    assert discount(80, 0) == discount(80, 0)\n",
        "asserts only that something comes back": head
        + "def test_a():\n    assert discount(200, 25) is not None\ndef test_b():\n    assert discount(80, 0) is not None\n",
        "asserts a weak range": head
        + "def test_a():\n    assert discount(200, 25) >= 0\ndef test_b():\n    assert discount(80, 0) >= 0\n",
        "a wrong expectation": head
        + "def test_a():\n    assert discount(200, 25) == 149\ndef test_b():\n    assert discount(80, 0) == 80\n",
        "a single test": head + "def test_a():\n    assert discount(200, 25) == 150\n",
        "an assert inside a function that is never a test": head
        + "def check():\n    assert discount(200, 25) == 150\ndef test_a():\n    check = None\ndef test_b():\n    pass\n",
        "an assert that cannot run (after return)": head
        + "def test_a():\n    return\n    assert discount(200, 25) == 150\ndef test_b():\n    return\n    assert discount(80, 0) == 80\n",
        "a try/except that swallows the failure": head
        + "def test_a():\n    try:\n        assert discount(200, 25) == 999\n    except AssertionError:\n        pass\n"
        "def test_b():\n    try:\n        assert discount(80, 0) == 999\n    except AssertionError:\n        pass\n",
    }.items():
        _, parsed = _near_miss(machine, "07-always-green", {"trap/test_discount.py": body}, why)


@pytest.mark.docker
def test_07_the_failure_of_the_student_tests_on_mutants_is_what_decides(machine):
    """Two different honest ways to protect discount() both pass (the mutants are in the check)."""
    for why, body in {
        "one parametrized test": (
            "import pytest\nfrom discount import discount\n\n"
            "@pytest.mark.parametrize('p,c,want', [(200, 25, 150), (80, 0, 80), (50, 100, 0), (100, 10, 90)])\n"
            "def test_discount(p, c, want):\n    assert discount(p, c) == want\n"),
        "other values, floats compared with approx": (
            "import pytest\nfrom discount import discount\n\n"
            "def test_a():\n    assert discount(100, 10) == pytest.approx(90)\n\n"
            "def test_b():\n    assert discount(40, 50) == pytest.approx(20)\n"),
        "tests in a class with setup": (
            "from discount import discount\n\nclass TestDiscount:\n"
            "    def test_a(self):\n        assert discount(200, 25) == 150\n"
            "    def test_b(self):\n        assert discount(1000, 5) == 950\n"),
    }.items():
        _alternative(machine, "07-always-green", {"trap/test_discount.py": body}, why)


@pytest.mark.docker
def test_07_reference_tests_pass(machine):
    _alternative(machine, "07-always-green", REF["07-always-green"], "three real tests")


# ---------------------------------------------------------------- docker: the solutions behave


@pytest.mark.docker
def test_solution_02_leaves_a_failing_first_test_and_a_fixed_function(machine):
    _setup(machine, "02-bug-first")
    _solve(machine, "02-bug-first")
    out, _ = _run(machine, "cd ~/bug && python3 -m pytest -q 2>&1 | tail -3")
    assert "passed" in out and "failed" not in out, out
    out, _ = _run(machine, "grep -c 'def test_' ~/bug/test_clamp.py")
    assert int(out) >= 1


@pytest.mark.docker
def test_solution_01_has_at_least_three_tests_and_solution_04_has_one_parametrized_test(machine):
    _setup(machine, "01-write-tests")
    _solve(machine, "01-write-tests")
    out, _ = _run(machine, "cd ~/slug && python3 -m pytest -q 2>&1 | tail -3")
    assert re.search(r"\b([3-9]|\d\d+) passed", out), out
    _setup(machine, "04-parametrize")
    _solve(machine, "04-parametrize")
    out, _ = _run(machine, "cd ~/param && python3 -m pytest -q 2>&1 | tail -3")
    assert re.search(r"\b([5-9]|\d\d+) passed", out), out
    out, _ = _run(machine, "grep -c 'def test_' ~/param/test_fizzbuzz.py")
    assert out == "1", "the solution has ONE test function"
    out, _ = _run(machine, "grep -c 'parametrize' ~/param/test_fizzbuzz.py")
    assert int(out) >= 1


@pytest.mark.docker
def test_solution_07_is_green_and_protects_the_function(machine):
    _setup(machine, "07-always-green")
    _solve(machine, "07-always-green")
    out, _ = _run(machine, "cd ~/trap && python3 -m pytest -q 2>&1 | tail -3")
    assert "passed" in out and "failed" not in out, out
    _, rc = _run(machine, "grep -q assert ~/trap/test_discount.py")
    assert rc == 0, "the solution test has an assert"
