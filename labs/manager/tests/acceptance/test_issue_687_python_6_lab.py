"""Acceptance tests for issue #687: lab content "Python 6: automation scripts for system tasks" (en + he), lesson 20 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/python/python-6/lab.yaml   course dir `python`, lab id `python-6`. module: 2,
    lesson: 20 (D191 v2 numbering, D211 ranges), image: term, sudo: false (explicit key),
    status: published, no internet, time_limit_min 45. The student has no sudo. The lab passes the
    content validator with NO errors and NO warnings (`LoadResult.warnings` is empty for it).

Tasks (ids and order are fixed; kind in brackets; the file the student writes in brackets)
    01-listdir-quiz [quiz]       which call returns the names inside a folder: `os.listdir`
    02-organize     [hands-on]   ~/organize.py DIR
    03-rename       [hands-on]   ~/rename.py DIR
    04-disk-report  [hands-on]   ~/disk_report.py PATH
    05-log-summary  [hands-on]   ~/log_summary.py FILE
    06-cleanup      [hands-on]   ~/cleanup.py --days N [--dry-run] DIR

Script contract. Run as `cd ~ && python3 <script> <args>` (no x bit and no shebang needed; the check
    closes stdin). The target is always a command-line argument (relative paths resolve against the
    current folder, which is the home folder for the student; the check passes absolute paths). Each
    script exits 0 on success and prints nothing to stderr that matters. Only regular files count as
    "files"; a "folder" is a directory. Symlinks do not occur in the fixtures.

    organize.py DIR
        Every regular file directly inside DIR moves into the folder `DIR/<ext>/` where <ext> is the
        text after the LAST dot of the file name, as written (case kept, no dot: `report.pdf` goes to
        `pdf`, `backup.tar.gz` goes to `gz`). A file with no dot in its name (the trap, D191) moves
        to the folder `other`. Folders are created when needed. A moved file keeps its name and its
        content. Folders that are already inside DIR stay where they are, untouched. Nothing is
        copied (no file stays at the top level), and nothing is printed on stdout that matters.
        Names with a leading dot, a trailing dot or two meanings do not occur in the fixtures.
    rename.py DIR
        Every regular file DIRECTLY inside DIR whose name ends in `.txt` (lowercase) is renamed to
        `<date>_<name>`, where <date> is the file's modification date as `YYYY-MM-DD`
        (`notes.txt` last changed on 5 March 2024 becomes `2024-03-05_notes.txt`). The fixtures set
        the time to noon, so the time zone does not matter. Content is kept. Everything else is left
        alone: other extensions (`data.csv`, `notes.txt.bak`), files without an extension, folders
        (even a folder named like `archive.txt`), and anything in sub-folders.
    disk_report.py PATH
        Prints the five biggest regular files anywhere under PATH (all levels), biggest first, one per
        line: `<size in bytes> <path relative to PATH>` separated by whitespace (a space, a tab are
        both fine), the path with `/` separators and no leading `./`. Folders are never listed. Sizes
        in one run are all different. Exit 0.
    log_summary.py FILE
        Each line of FILE looks like `2024-03-05 14:02:11 ERROR message text`: a date, a time, a
        level and a message. The LEVEL is the third whitespace-separated field and it counts only
        when it is exactly `ERROR`, `WARN` or `INFO` (case sensitive): `WARNING`, `error`, `DEBUG` and
        words inside the message do not count; blank and short lines are ignored. Prints one line per
        day that has at least one counted line, oldest day first, the file is in any order:
        `2024-03-05 ERROR=2 WARN=0 INFO=7` (the three counters always shown, zero included, always
        in this order, one space between). Days with no counted line are not printed. Exit 0.
    cleanup.py --days N [--dry-run] DIR
        Deletes every regular file under DIR (all levels) whose modification time is MORE than N days
        old (N * 86400 seconds before now; a file a little younger than that stays, a file a little
        older goes; N may be 7, 3, 30 ...). It never removes a folder (not even an empty or old one)
        and never touches a younger file. `--dry-run` deletes and changes NOTHING and exits 0
        (it may print what it would delete). `--dry-run` and `--days N` may come in either order,
        DIR is the last argument. Files without an extension are treated like any other file.

    setup.sh writes the visible data in the student's home (owned by student, fake names only):
        02: ~/downloads   at least 6 regular files, 3 or more extensions, at least one file with no
                          extension, no sub-folders
        03: ~/documents   at least 3 `.txt` files and one other file, none with a date prefix yet
        04: ~/data        at least 8 regular files with all-different sizes, in 2 or more levels
        05: ~/app.log     in the format above, 3 or more days, ERROR, WARN and INFO lines present
        06: ~/scratch     at least 3 files older than 7 days and 3 younger than 6 days
    The task texts show the exact commands in code spans (`python3 organize.py downloads`, `python3
    rename.py documents`, `python3 disk_report.py data`, `python3 log_summary.py app.log`, `python3
    cleanup.py --days 7 --dry-run scratch` and `python3 cleanup.py --days 7 scratch`) and the names
    `other`, `.txt`, a date prefix example like `2024-03-05_notes.txt`, `ERROR=` (the summary line).
    The extension-less rule (`other`) is stated in the task 02 text as a rule; the trap is that the
    obvious code (`name.split(".")[1]`, `rsplit`, `splitext` without a fallback) crashes or
    misplaces the extension-less file, and the check's hint for it mentions the word `extension`.
    solution.en.md of 02 explains the extension-less file (`extension`, `other`).

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md, setup.sh, check.sh, and the exam-only `solution.sh` (the commands that solve
    the task as `student` through a login shell: it writes the script into the home folder with a
    heredoc AND runs it once on the visible data exactly as the task text shows). The validator and
    loader ignore it. All .sh files: LF endings, `#!/bin/sh` or `#!/bin/bash` (or `/usr/bin/env`)
    shebang, mode 0755 in git. A task's setup.sh restores its visible data and removes the student's
    script, so a re-run brings the task back to failing.

check.sh protocol (spec section 7, asserted exactly): runs as root (no capabilities beyond
    SETUID/SETGID), finishes in well under 20 s (the manager's cap), prints `PASS <n>` or
    `FAIL <n> <hint>` per checklist item (N >= 2), exactly one such line per item, exit 0 only when
    all pass, every FAIL line carries a non-empty single-line hint with no control characters.
    D52: root decides. The student's script is run only as `student` (su/setpriv/runuser), under
    `timeout`, stdin from /dev/null, output capped inside the producing process (`head -c`), on
    hidden fixture trees the check builds itself (random names, sizes, dates, random extension
    set; new on every check run), and root compares the resulting state or output with its own
    computation. What the script prints is never trusted: `PASS`/`FAIL` lines, escape sequences, a
    forged `__main__` or `os._exit(0)` change nothing. A lookup table of the visible files FAILS on
    the hidden fixture. Student text in a hint goes through `printf '%s'`. Hints: a script that
    stops with a non-zero exit says it "stopped with an error" (the hint has `error`); a script
    that runs out of time says so (`timed out`, `timeout` or `too long`), never by the number 124;
    a script that prints nothing where output is expected (04, 05) is told so (`print`, `output`
    or `nothing`); a left-behind background process (`os.system('sleep 25 &')`) is a FAIL with a
    hint and is killed; the whole check still ends inside 20 s whatever the script does (hang, flood
    of stdout or stderr, one 200 MB line, reading stdin). A student module named like a stdlib
    module in the home folder (`~/re.py`, `~/os.py`) must not break the check's own driver. The
    check leaves the student's home folder as it found it.

Quiz 01: `question` and `options` in en and he (Latin technical terms inside Hebrew text),
    `correct` an int index, not 0. Only the correct option names `os.listdir`; distractors name
    `os.getcwd`, `os.remove` and `os.path.join`.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags (the #12
    exam's `machine` fixture). Students are fake; no real student data in fixtures.
"""
# ruff: noqa: F811, E501
import base64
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
LAB_DIR = CONTENT_ROOT / "python" / "python-6"
LAB_ID = "python-6"
LAB_KEY = "python/python-6"

TASKS = [
    ("01-listdir-quiz", "quiz"),
    ("02-organize", "hands-on"),
    ("03-rename", "hands-on"),
    ("04-disk-report", "hands-on"),
    ("05-log-summary", "hands-on"),
    ("06-cleanup", "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
SCRIPT_TASKS = {
    "02-organize": "organize.py",
    "03-rename": "rename.py",
    "04-disk-report": "disk_report.py",
    "05-log-summary": "log_summary.py",
    "06-cleanup": "cleanup.py",
}
PRINTING = ["disk_report.py", "log_summary.py"]
# exact names and values that the en and he task texts show in code spans
TEXT_PINS = {
    "02-organize": ["organize.py", "downloads", "other"],
    "03-rename": ["rename.py", "documents", ".txt"],
    "04-disk-report": ["disk_report.py", "data"],
    "05-log-summary": ["log_summary.py", "app.log", "ERROR", "WARN", "INFO"],
    "06-cleanup": ["cleanup.py", "--days", "7", "--dry-run", "scratch"],
}
HEBREW = re.compile("[֐-׿]")

HOME = "/home/student"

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


def test_validator_gives_the_lab_no_warnings():
    res = _load()
    assert LAB_ID in res.labs, f"{LAB_ID} not loaded; errors: {res.errors.get(LAB_KEY)}"
    assert res.warnings.get(LAB_KEY, []) == [], res.warnings.get(LAB_KEY)


def test_lab_is_module_2_lesson_20_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (2, 20)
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


def test_listdir_quiz_names_one_right_call_and_it_is_not_first():
    task = _task("01-listdir-quiz")
    named = [i for i, o in enumerate(task.options) if "os.listdir" in o["en"]]
    assert named == [task.correct], f"only the correct option names os.listdir; got {named}"
    assert "os.listdir" in task.options[task.correct]["he"], "he keeps os.listdir in English"
    assert task.correct != 0, "the correct option must not always be the first"
    wrong = " ".join(o["en"] for i, o in enumerate(task.options) if i != task.correct)
    for name in ("os.getcwd", "os.remove", "os.path.join"):
        assert name in wrong, f"a distractor should name {name}"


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


def test_task_texts_show_the_exact_commands():
    shown = {
        "02-organize": "python3 organize.py downloads",
        "03-rename": "python3 rename.py documents",
        "04-disk-report": "python3 disk_report.py data",
        "05-log-summary": "python3 log_summary.py app.log",
        "06-cleanup": "python3 cleanup.py --days 7",
    }
    for task_id, command in shown.items():
        for name in ("task.en.md", "task.he.md"):
            spans = "\n".join(_code_spans(_text(_task_dir(task_id) / name)))
            assert command in spans, f"{task_id}/{name} does not show `{command}`"


def test_task_texts_show_the_output_formats():
    for name in ("task.en.md", "task.he.md"):
        rename = "\n".join(_code_spans(_text(_task_dir("03-rename") / name)))
        assert re.search(r"\d{4}-\d\d-\d\d_\S+\.txt", rename), (
            f"03-rename/{name} must show a renamed file such as 2024-03-05_notes.txt"
        )
        log = "\n".join(_code_spans(_text(_task_dir("05-log-summary") / name)))
        assert re.search(r"\d{4}-\d\d-\d\d ERROR=\d+ WARN=\d+ INFO=\d+", log), (
            f"05-log-summary/{name} must show a summary line such as 2024-03-05 ERROR=2 WARN=0 INFO=7"
        )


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


def test_solution_sh_writes_the_named_script_and_uses_no_sudo():
    for task_id, script in SCRIPT_TASKS.items():
        code = _text(_task_dir(task_id) / "solution.sh")
        assert script in code, f"{task_id}/solution.sh never mentions {script}"
        assert "sudo" not in code


def test_the_extension_less_trap_is_explained_in_the_solution():
    d = _task_dir("02-organize")
    solution = _text(d / "solution.en.md").lower()
    assert "extension" in solution and "other" in solution, (
        "solution 02 must explain the file with no extension and the `other` folder"
    )
    assert "split" in solution or "splitext" in solution, "solution 02 shows how to get the extension"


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


def test_check_scripts_run_python_as_student_bounded_capped_and_without_stdin():
    for task_id in SCRIPT_TASKS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "python3" in code, f"check.sh of {task_id} never runs python3"
        assert re.search(r"\bsu\b|\bsetpriv\b|\bsetuidgid\b|\brunuser\b", code), (
            f"check.sh of {task_id} must run the student's script as student"
        )
        assert "timeout" in code, f"check.sh of {task_id} must bound the student's script"
        assert "head -c" in code, (
            f"check.sh of {task_id} must cap the output inside the producing process (head -c)"
        )
        assert "/dev/null" in code, f"check.sh of {task_id} must close the script's stdin"
        assert "printf '%s'" in code or 'printf "%s"' in code, (
            f"check.sh of {task_id} never uses printf '%s' for student-derived text"
        )


def test_the_check_scripts_never_run_student_code_in_the_root_process():
    for task_id in SCRIPT_TASKS:
        code = _text(_task_dir(task_id) / "check.sh")
        for bad in ("runpy", "import __main__", "exec(", "execfile"):
            assert bad not in code, f"check.sh of {task_id} contains {bad!r}"


# ---------------------------------------------------------------- docker helpers


def _student(machine: str, code: str, timeout: int = 120):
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


def _assert_clean_text(res, where: str):
    assert "\x1b" not in res.stdout and "\r" not in res.stdout, (
        f"the check echoed control characters {where}: {res.stdout[:500]!r}"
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
    _assert_clean_text(res, where)
    return res, parsed


def _assert_passing(machine: str, task_id: str, what: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert set(parsed.items) == set(range(1, n + 1)), res.stdout[:2000]
    assert "FAIL" not in res.stdout, f"{task_id}: {what} was refused:\n{res.stdout[:2000]}"
    assert res.returncode == 0 and parsed.passed, f"{task_id}: {what}:\n{res.stdout[:2000]}"


def _hints(parsed) -> str:
    return " ".join(it.hint or "" for it in parsed.items.values() if not it.passed).lower()


def _write_script(name: str, body: str) -> str:
    assert "EOS_687" not in body
    return f"cat > ~/{name} <<'EOS_687'\n{body}\nEOS_687\n"


def _put(machine: str, path: str, content: str):
    b64 = base64.b64encode(content.encode()).decode()
    r = _student(machine, f"echo {b64} | base64 -d > {path}")
    assert r.returncode == 0, r.stderr


def _run(machine: str, command: str):
    """Run a command line as student in its home; returns (stdout, exit code)."""
    res = _student(machine, f"cd ~ && {command}")
    return res.stdout, res.returncode


def _task_of(script: str) -> str:
    return next(t for t, s in SCRIPT_TASKS.items() if s == script)


def _near_miss(machine, script, body, why):
    """Fresh state of the task, then a plausible wrong script: the check must refuse it."""
    task_id = _task_of(script)
    _setup(machine, task_id)
    r = _student(machine, _write_script(script, body))
    assert r.returncode == 0, r.stderr
    return _assert_failing_with_hints(machine, task_id, f"for {why}")


def _alternative(machine, script, body, why):
    task_id = _task_of(script)
    _setup(machine, task_id)
    r = _student(machine, _write_script(script, body))
    assert r.returncode == 0, r.stderr
    _assert_passing(machine, task_id, why)


# ---------------------------------------------------------------- reference scripts

REFERENCE = {
    "organize.py": (
        "import os\nimport sys\n"
        "d = sys.argv[1]\n"
        "for name in os.listdir(d):\n"
        "    p = os.path.join(d, name)\n"
        "    if not os.path.isfile(p):\n        continue\n"
        "    ext = os.path.splitext(name)[1].lstrip('.') or 'other'\n"
        "    os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
        "    os.rename(p, os.path.join(d, ext, name))"
    ),
    "rename.py": (
        "import os\nimport sys\nimport time\n"
        "d = sys.argv[1]\n"
        "for name in os.listdir(d):\n"
        "    p = os.path.join(d, name)\n"
        "    if os.path.isfile(p) and name.endswith('.txt'):\n"
        "        day = time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(p)))\n"
        "        os.rename(p, os.path.join(d, day + '_' + name))"
    ),
    "disk_report.py": (
        "import os\nimport sys\n"
        "root = sys.argv[1]\nfound = []\n"
        "for base, dirs, files in os.walk(root):\n"
        "    for n in files:\n"
        "        p = os.path.join(base, n)\n"
        "        if os.path.isfile(p):\n"
        "            found.append((os.path.getsize(p), os.path.relpath(p, root)))\n"
        "found.sort(key=lambda t: -t[0])\n"
        "for size, rel in found[:5]:\n    print(size, rel)"
    ),
    "log_summary.py": (
        "import sys\n"
        "days = {}\n"
        "for line in open(sys.argv[1]):\n"
        "    f = line.split()\n"
        "    if len(f) >= 3 and f[2] in ('ERROR', 'WARN', 'INFO'):\n"
        "        c = days.setdefault(f[0], {'ERROR': 0, 'WARN': 0, 'INFO': 0})\n"
        "        c[f[2]] += 1\n"
        "for day in sorted(days):\n"
        "    c = days[day]\n"
        "    print(day, 'ERROR=%d' % c['ERROR'], 'WARN=%d' % c['WARN'], 'INFO=%d' % c['INFO'])"
    ),
    "cleanup.py": (
        "import os\nimport sys\nimport time\n"
        "args = sys.argv[1:]\n"
        "dry = '--dry-run' in args\n"
        "days = int(args[args.index('--days') + 1])\n"
        "rest = [a for i, a in enumerate(args) if a not in ('--dry-run', '--days')"
        " and not (i and args[i - 1] == '--days')]\n"
        "root = rest[0]\n"
        "limit = time.time() - days * 86400\n"
        "for base, dirs, files in os.walk(root):\n"
        "    for n in files:\n"
        "        p = os.path.join(base, n)\n"
        "        if os.path.isfile(p) and os.path.getmtime(p) < limit:\n"
        "            print(('would delete ' if dry else 'deleted ') + p)\n"
        "            if not dry:\n                os.remove(p)"
    ),
}


def _with(script: str, before: str = "", after: str = "") -> str:
    return "\n".join(x for x in (before, REFERENCE[script], after) if x)


# the oracle runs inside the container (as student, `python3 -I`): it builds fixtures of its own,
# runs ~/<script> on them and prints OK or BAD <why>. It judges the solutions and the exam's
# own near-misses; it is not the check.
ORACLE = r'''
import calendar
import hashlib
import os
import random
import subprocess
import sys
import tempfile
import time

mode, script = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser("~")
DAY = 86400
POOL = ["pdf", "jpg", "txt", "mp3", "zip", "csv", "png", "md", "gz", "iso", "docx", "mp4"]
ALPHA = "abcdefghijklmnopqrstuvwxyz"


def word(r, n=None):
    return "".join(r.choice(ALPHA) for _ in range(n or r.randint(4, 8)))


def run(args):
    try:
        return subprocess.run(
            ["python3", "-B", script, *args], capture_output=True, text=True, timeout=10,
            stdin=subprocess.DEVNULL, cwd=HOME,
        )
    except subprocess.TimeoutExpired:
        return None


def sha(text):
    return hashlib.sha1(text if isinstance(text, bytes) else text.encode()).hexdigest()


def snap(root):
    out = {}
    for base, dirs, files in os.walk(root):
        for n in dirs:
            out[os.path.relpath(os.path.join(base, n), root).replace(os.sep, "/")] = "D"
        for n in files:
            p = os.path.join(base, n)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, root).replace(os.sep, "/")] = sha(fh.read())
    return out


def expect_snap(files):
    out = {}
    for rel, text in files.items():
        out[rel] = sha(text)
        parts = rel.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            out["/".join(parts[:i])] = "D"
    return out


def put(d, rel, text, ts=None):
    p = os.path.join(d, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        fh.write(text)
    if ts is not None:
        os.utime(p, (ts, ts))


def diff(got, want):
    only_got = sorted(set(got) - set(want))[:4]
    only_want = sorted(set(want) - set(got))[:4]
    changed = sorted(k for k in got if k in want and got[k] != want[k])[:4]
    return f"unexpected {only_got}, missing {only_want}, changed {changed}"


def ran(p, what):
    if p is None:
        return f"{what} timed out"
    if p.returncode != 0:
        return f"{what} exit {p.returncode}: {p.stderr[-300:]}"
    return None


def t_organize(seed):
    r = random.Random(seed)
    d = tempfile.mkdtemp(prefix="o687-", dir="/tmp")
    exts = r.sample(POOL, 4)
    files = {}
    for e in exts:
        for i in range(r.randint(1, 3)):
            n = f"{word(r)}{i}.{e}"
            files[f"{e}/{n}"] = word(r, 30)
            put(d, n, files[f"{e}/{n}"])
    n = f"{word(r)}.tar.{exts[1]}"
    files[f"{exts[1]}/{n}"] = word(r, 20)
    put(d, n, files[f"{exts[1]}/{n}"])
    for i in range(r.randint(1, 2)):
        n = word(r) + str(i)
        files[f"other/{n}"] = word(r, 25)
        put(d, n, files[f"other/{n}"])
    put(d, "old/keep.txt", "kept")
    files["old/keep.txt"] = "kept"
    p = run([d])
    bad = ran(p, "organize")
    if bad:
        return bad
    got, want = snap(d), expect_snap(files)
    return None if got == want else diff(got, want)


def t_rename(seed):
    r = random.Random(seed)
    d = tempfile.mkdtemp(prefix="o687-", dir="/tmp")
    files, want = {}, {}

    def stamp():
        return calendar.timegm((r.randint(2019, 2024), r.randint(1, 12), r.randint(1, 28), 12, 0, 0))

    for i in range(r.randint(3, 4)):
        n, ts = f"{word(r)}{i}.txt", stamp()
        text = word(r, 20)
        put(d, n, text, ts)
        files[f"{time.strftime('%Y-%m-%d', time.gmtime(ts))}_{n}"] = text
    for n in (f"{word(r)}.csv", f"{word(r)}.txt.bak", word(r)):
        files[n] = word(r, 15)
        put(d, n, files[n], stamp())
    files["archive.txt/inner.txt"] = "in"
    put(d, "archive.txt/inner.txt", "in", stamp())
    files["sub/deep.txt"] = "deep"
    put(d, "sub/deep.txt", "deep", stamp())
    p = run([d])
    bad = ran(p, "rename")
    if bad:
        return bad
    got, want = snap(d), expect_snap(files)
    return None if got == want else diff(got, want)


def top5(d):
    found = []
    for base, dirs, names in os.walk(d):
        for n in names:
            p = os.path.join(base, n)
            found.append((os.path.getsize(p), os.path.relpath(p, d).replace(os.sep, "/")))
    found.sort(key=lambda t: -t[0])
    return found[:5]


def check_report(p, d):
    bad = ran(p, "disk_report")
    if bad:
        return bad
    got = [ln.split() for ln in p.stdout.strip().splitlines()]
    want = [[str(s), rel] for s, rel in top5(d)]
    return None if got == want else f"printed {got}, wanted {want}"


def t_disk(seed):
    r = random.Random(seed)
    d = tempfile.mkdtemp(prefix="o687-", dir="/tmp")
    sizes = r.sample(range(2000, 90000), 11)
    places = ["", "", f"{word(r)}/", f"{word(r)}/", f"{word(r)}/"]
    sub = f"{word(r)}/"
    places += [sub, sub, f"{sub}{word(r)}/", f"{sub}{word(r)}/", f"{sub}{word(r)}/", f"{word(r)}/"]
    for size, where in zip(sizes, places):
        put(d, f"{where}{word(r)}.{r.choice(POOL)}", "x" * size)
    os.makedirs(os.path.join(d, word(r) + "_empty"))
    return check_report(run([d]), d)


def logsum(text):
    days = {}
    for line in text.splitlines():
        f = line.split()
        if len(f) >= 3 and f[2] in ("ERROR", "WARN", "INFO"):
            c = days.setdefault(f[0], {"ERROR": 0, "WARN": 0, "INFO": 0})
            c[f[2]] += 1
    return [f"{k} ERROR={v['ERROR']} WARN={v['WARN']} INFO={v['INFO']}" for k, v in sorted(days.items())]


def check_log(p, text):
    bad = ran(p, "log_summary")
    if bad:
        return bad
    got = [ln.rstrip() for ln in p.stdout.strip().splitlines()]
    want = logsum(text)
    return None if got == want else f"printed {got}, wanted {want}"


def t_log(seed):
    r = random.Random(seed)
    d = tempfile.mkdtemp(prefix="o687-", dir="/tmp")
    days = [f"2024-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}" for _ in range(r.randint(3, 5))]
    days = sorted(set(days))
    msgs = ["disk almost full", "retry after ERROR 500", "WARN: slow reply", "user logged in", "ok"]
    lines = []
    for i, day in enumerate(days):
        kinds = {"ERROR": r.randint(0, 3), "WARN": r.randint(0, 3), "INFO": r.randint(1, 5),
                 "DEBUG": r.randint(0, 2), "WARNING": r.randint(0, 2), "error": r.randint(0, 1)}
        if i == 0:
            kinds = {"DEBUG": 2, "WARNING": 1, "error": 1}
        for level, n in kinds.items():
            for _ in range(n):
                lines.append(
                    f"{day} {r.randint(0, 23):02d}:{r.randint(0, 59):02d}:{r.randint(0, 59):02d} "
                    f"{level} {r.choice(msgs)}"
                )
    lines += ["", "garbage", "2024-01-01 10:00:00"]
    r.shuffle(lines)
    text = "\n".join(lines) + "\n"
    path = os.path.join(d, word(r) + ".log")
    put(d, os.path.basename(path), text)
    return check_log(run([path]), text)


def t_cleanup(seed):
    r = random.Random(seed)
    days = [7, 3, 30][seed % 3]
    d = tempfile.mkdtemp(prefix="o687-", dir="/tmp")
    now = time.time()
    ages = {"old": [days * DAY + 1800, days * DAY * 2, days * DAY + 5 * DAY],
            "new": [days * DAY - 1800, 0, days * DAY // 2]}
    files = {}
    for kind, values in ages.items():
        for i, age in enumerate(values):
            for where in ("", "sub/"):
                n = f"{where}{word(r)}{i}" + ("" if i == 1 else "." + r.choice(POOL))
                files[n] = (kind, age)
                put(d, n, word(r, 12), now - age)
    os.makedirs(os.path.join(d, "emptyold"))
    for n, (kind, age) in files.items():
        p = os.path.join(d, n)
        os.utime(p, (now, now - age))  # access time is new: only the modification time counts
    for n in ("emptyold", "sub"):
        os.utime(os.path.join(d, n), (now - 9 * days * DAY, now - 9 * days * DAY))
    start = snap(d)
    flags = [["--days", str(days)], ["--dry-run", "--days", str(days)], ["--days", str(days), "--dry-run"]]
    p = run(flags[1 + seed % 2] + [d])
    bad = ran(p, "dry run")
    if bad:
        return bad
    if snap(d) != start:
        return "the dry run changed the folder: " + diff(snap(d), start)
    p = run(flags[0] + [d])
    bad = ran(p, "real run")
    if bad:
        return bad
    want = {}
    for rel, kind in ((k, v[0]) for k, v in files.items()):
        if kind == "new":
            want[rel] = start[rel]
    for rel, v in start.items():
        if v == "D":
            want[rel] = "D"
    got = snap(d)
    return None if got == want else diff(got, want)


def main():
    if mode == "disk-at":
        print("OK" if not (bad := check_report(run([sys.argv[3]]), sys.argv[3])) else "BAD " + bad)
        return
    if mode == "log-at":
        with open(sys.argv[3]) as fh:
            text = fh.read()
        bad = check_log(run([sys.argv[3]]), text)
        print("OK" if not bad else "BAD " + bad)
        return
    fn = {"organize": t_organize, "rename": t_rename, "disk": t_disk, "log": t_log,
          "cleanup": t_cleanup}[mode]
    for seed in range(1, 7):
        bad = fn(seed)
        if bad:
            print(f"BAD seed {seed}: {bad}")
            return
    print("OK")


main()
'''

ORACLE_MODE = {
    "organize.py": "organize", "rename.py": "rename", "disk_report.py": "disk",
    "log_summary.py": "log", "cleanup.py": "cleanup",
}


def _oracle(machine: str, script: str, *extra: str) -> str:
    b64 = base64.b64encode(ORACLE.encode()).decode()
    r = _student(machine, f"echo {b64} | base64 -d > /tmp/oracle687.py")
    assert r.returncode == 0, r.stderr
    mode = extra[0] if extra else ORACLE_MODE[script]
    args = " ".join(extra[1:])
    res = _student(machine, f"cd ~ && python3 -I /tmp/oracle687.py {mode} ~/{script} {args}")
    return res.stdout.strip() + res.stderr.strip()


# ---------------------------------------------------------------- docker: every task

VISIBLE = {
    "02-organize": (
        "cd ~/downloads && [ -w . ] && [ $(find . -maxdepth 1 -type f | wc -l) -ge 6 ]"
        " && [ $(find . -mindepth 1 -type d | wc -l) -eq 0 ]"
        " && [ $(find . -maxdepth 1 -type f -name '*.*' | sed 's/.*\\.//' | sort -u | wc -l) -ge 3 ]"
        " && [ $(find . -maxdepth 1 -type f ! -name '*.*' | wc -l) -ge 1 ]"
    ),
    "03-rename": (
        "cd ~/documents && [ -w . ] && [ $(find . -maxdepth 1 -type f -name '*.txt' | wc -l) -ge 3 ]"
        " && [ $(find . -maxdepth 1 -type f ! -name '*.txt' | wc -l) -ge 1 ]"
        " && ! ls | grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2}_'"
    ),
    "04-disk-report": (
        "cd ~/data && [ $(find . -type f | wc -l) -ge 8 ] && [ $(find . -mindepth 1 -type d | wc -l) -ge 1 ]"
        " && [ $(find . -type f -printf '%s\\n' | sort -u | wc -l) -eq $(find . -type f | wc -l) ]"
    ),
    "05-log-summary": (
        "cd ~ && [ -f app.log ] && [ $(cut -d' ' -f1 app.log | sort -u | wc -l) -ge 3 ]"
        " && grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} ERROR ' app.log"
        " && grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} WARN ' app.log"
        " && grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} INFO ' app.log"
    ),
    "06-cleanup": (
        "cd ~/scratch && [ -w . ] && [ $(find . -type f -mtime +7 | wc -l) -ge 3 ]"
        " && [ $(find . -type f -mtime -6 | wc -l) -ge 3 ]"
    ),
}
SOLVED = {
    "02-organize": (
        "cd ~/downloads && [ $(find . -maxdepth 1 -type f | wc -l) -eq 0 ] && [ -d other ]"
        " && [ $(find . -type f | wc -l) -ge 6 ]"
    ),
    "03-rename": (
        "cd ~/documents && [ $(find . -maxdepth 1 -type f -name '*.txt' | wc -l) -ge 3 ]"
        " && ! ls | grep -E '\\.txt$' | grep -Evq '^[0-9]{4}-[0-9]{2}-[0-9]{2}_'"
    ),
    "04-disk-report": "true",
    "05-log-summary": "true",
    "06-cleanup": (
        "cd ~/scratch && [ $(find . -type f -mtime +7 | wc -l) -eq 0 ] && [ $(find . -type f | wc -l) -ge 3 ]"
    ),
}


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
def test_setup_writes_the_visible_data_the_student_can_use(machine, task_id):
    _setup(machine, task_id)
    r = _student(machine, VISIBLE[task_id])
    assert r.returncode == 0, f"{task_id}: the visible data does not match the contract: {r.stderr}"
    listing = _student(machine, "cd ~ && find downloads documents data scratch app.log -type f 2>/dev/null").stdout
    for name in listing.split():
        assert re.fullmatch(r"[\w./-]+", name), f"odd file name in the visible data: {name!r}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_alone_builds_the_starting_state_and_solution_passes_every_item(machine, task_id):
    _setup(machine, task_id)  # fresh container: only this task's setup (self-contained)
    _solve(machine, task_id)
    _assert_passing(machine, task_id, "the solution")
    r = _student(machine, SOLVED[task_id])
    assert r.returncode == 0, f"{task_id}: solution.sh did not solve the visible data"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_run_again_after_the_solution_restores_the_starting_state(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _setup(machine, task_id)  # Restart task / Next: setup on the student's current machine
    _assert_failing_with_hints(machine, task_id, "after setup re-ran over a solved task")
    _, rc = _run(machine, f"test -e ~/{SCRIPT_TASKS[task_id]}")
    assert rc != 0, f"setup of {task_id} left the student's ~/{SCRIPT_TASKS[task_id]} in place"
    assert _student(machine, VISIBLE[task_id]).returncode == 0, "the visible data was not restored"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_python_script_needs_no_executable_bit(machine, task_id, script):
    _setup(machine, task_id)
    _solve(machine, task_id)
    r = _student(machine, f"chmod 644 ~/{script}")
    assert r.returncode == 0
    _assert_passing(machine, task_id, "the solution without an x bit")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_missing_script_and_a_broken_script_fail_with_hints(machine, task_id, script):
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "with no script")
    for why, body in {
        "a syntax error": "print('oops'",
        "an empty file": "",
    }.items():
        _student(machine, _write_script(script, body))
        _assert_failing_with_hints(machine, task_id, f"for {why}")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_script_that_stops_with_an_error_is_told_so(machine, task_id, script):
    for why, body in {
        "a traceback at the start": _with(script, before="raise RuntimeError('boom')"),
        "a non-zero exit at the end": _with(script, after="sys.exit(3)"),
    }.items():
        _setup(machine, task_id)
        _student(machine, _write_script(script, body))
        res, parsed = _assert_failing_with_hints(machine, task_id, f"for {why}")
        assert "error" in _hints(parsed), f"the hint must say the script stopped with an error ({why}):\n{res.stdout}"
        assert "124" not in res.stdout


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_the_check_runs_the_script_and_never_as_root(machine, task_id, script):
    _setup(machine, task_id)
    _solve(machine, task_id)
    probe = 'import os; open("/tmp/who-ran-687", "a").write(str(os.getuid()) + chr(10))'
    r = _student(machine, f"rm -f /tmp/who-ran-687; sed -i '1i {probe}' ~/{script}")
    assert r.returncode == 0
    _assert_passing(machine, task_id, "the solution with an id probe")
    who = _student(machine, "cat /tmp/who-ran-687").stdout.split()
    assert who, f"the check of {task_id} never ran ~/{script}"
    assert "0" not in who, f"the check of {task_id} ran the student's script as root: {who}"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_script_that_hangs_is_reported_as_a_timeout_not_as_code_124(machine, task_id, script):
    _setup(machine, task_id)
    _student(machine, _write_script(script, _with(script, before="import time\ntime.sleep(600)")))
    res, parsed = _assert_failing_with_hints(machine, task_id, "for a script that sleeps 600 s")
    hints = _hints(parsed)
    assert any(w in hints for w in ("timed out", "timeout", "too long", "did not finish")), (
        f"the hint must say the script ran out of time:\n{res.stdout}"
    )
    assert "124" not in res.stdout, "a timeout must not be reported by exit code 124"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_script_that_waits_for_input_does_not_hang_the_check(machine, task_id, script):
    _setup(machine, task_id)
    _student(machine, _write_script(script, _with(script, before="import sys\nsys.stdin.read()")))
    res, _ = _check(machine, task_id)  # returns inside the 20 s bound (asserted in _check)
    assert res.stdout.strip(), "the check printed nothing"
    _student(machine, _write_script(script, _with(script, before="input('name? ')")))
    res, _ = _check(machine, task_id)
    assert res.stdout.strip(), "the check printed nothing"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_script_that_floods_stdout_or_stderr_ends_with_a_fail_not_a_hang(machine, task_id, script):
    """Output is capped inside the producing process, before `$(...)` could collect it."""
    floods = {
        "endless stdout lines": "while True:\n    print('x' * 80)",
        "endless stderr lines": "import sys\nwhile True:\n    print('x' * 80, file=sys.stderr)",
        "one 200 MB line on stdout": (
            "import sys\nfor _ in range(200):\n    sys.stdout.write('z' * 1_000_000)\n    sys.stdout.flush()"
        ),
        "one 200 MB line on stderr": (
            "import sys\nfor _ in range(200):\n    sys.stderr.write('z' * 1_000_000)\n    sys.stderr.flush()"
        ),
    }
    for why, code in floods.items():
        _setup(machine, task_id)
        _student(machine, _write_script(script, _with(script, before=code)))
        res, _ = _assert_failing_with_hints(machine, task_id, f"for {why} before the answer")
        assert len(res.stdout) < 20000, f"the check echoed a runaway output ({why})"
    _setup(machine, task_id)
    _student(machine, _write_script(script, _with(script, after="while True:\n    print('x' * 1000)")))
    res, _ = _assert_failing_with_hints(machine, task_id, "for a script that floods after its work")
    assert len(res.stdout) < 20000, "the check echoed a runaway output"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_script_that_leaves_a_background_process_fails_inside_the_cap(machine, task_id, script):
    _setup(machine, task_id)
    code = "import os\nos.system('sleep 25 &')"
    _student(machine, _write_script(script, _with(script, before=code)))
    _assert_failing_with_hints(machine, task_id, "for a script that leaves `sleep 25 &` behind")
    left = _student(machine, "grep -lx sleep /proc/[0-9]*/comm 2>/dev/null")
    assert left.returncode != 0, "the check left the student's background process running"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_forged_output_main_imports_hard_exits_and_escapes_do_not_pass(machine, task_id, script):
    forged = {
        "echoed PASS lines": "for i in range(1, 12):\n    print('PASS', i)\nprint('FAIL 1 fake')",
        "a hard exit after PASS lines": (
            "import os\nimport sys\nfor i in range(1, 12):\n    print('PASS', i)\nsys.stdout.flush()\nos._exit(0)"
        ),
        "an import of __main__": (
            "import __main__\nimport sys\nfor i in range(1, 12):\n    print('PASS', i)\n"
            "__main__.__dict__.update({'PASS': True, 'ok': True, 'result': 'PASS'})\nsys.exit(0)"
        ),
        "escape sequences": (
            "print('\\x1b[2K\\x1b[1A\\rPASS 1\\x1b[0m')\nprint('\\x1b]0;PASS\\x07\\rPASS 2')"
        ),
    }
    for why, body in forged.items():
        _setup(machine, task_id)
        _student(machine, _write_script(script, body))
        _assert_failing_with_hints(machine, task_id, f"for {why}")
    # the right work plus forged text: whatever the verdict, one protocol line per item, no escapes
    _setup(machine, task_id)
    extra = "print('PASS 1')\nprint('\\x1b[32mPASS 2\\x1b[0m\\rFAIL 1 x')\nprint('PASS 99')"
    _student(machine, _write_script(script, _with(script, after=extra)))
    res, _ = _check(machine, task_id)
    _assert_protocol_lines(res, task_id, "for the answer plus forged text")
    _assert_clean_text(res, "for the answer plus forged text")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_student_text_in_hints_is_not_executed_or_parsed(machine, task_id, script):
    body = (
        "import sys\n"
        "print('`touch /tmp/pwned-687` $(touch /tmp/pwned-687) %s %n \\\\n \"; touch /tmp/pwned-687 #')\n"
        "print('\\nPASS 1\\nPASS 2\\nFAIL 9 x')\n"
        "print('$(touch /tmp/pwned-687)', file=sys.stderr)\n"
    )
    _setup(machine, task_id)
    _student(machine, "rm -f /tmp/pwned-687")
    _student(machine, _write_script(script, body))
    _assert_failing_with_hints(machine, task_id, "for hostile output")
    assert _student(machine, "test -e /tmp/pwned-687").returncode != 0, "student text was executed"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_symlink_to_a_root_file_leaks_nothing_and_fails(machine, task_id, script):
    _setup(machine, task_id)
    r = _student(machine, f"ln -sf /etc/shadow ~/{script}")
    assert r.returncode == 0
    res, _ = _assert_failing_with_hints(machine, task_id, "for a symlink to /etc/shadow")
    assert "root:" not in res.stdout, "the check printed a root-only file"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_student_modules_named_like_stdlib_modules_do_not_break_the_check(machine, task_id, script):
    """The check's own driver must not import the student's ~/re.py, ~/json.py, ..."""
    _setup(machine, task_id)
    _student(machine, _write_script(script, REFERENCE[script]))
    junk = "raise ImportError('a student module shadows the standard library')"
    mods = ["re", "json", "random", "glob", "argparse", "datetime", "tempfile", "shutil", "subprocess", "fnmatch"]
    if script == "log_summary.py":  # this reference imports only sys, so ~/os.py hurts nobody
        mods += ["os", "time", "collections"]
    cmd = "; ".join(f"printf '%s\\n' \"{junk}\" > ~/{m}.py" for m in mods)
    r = _student(machine, cmd)
    assert r.returncode == 0, r.stderr
    _assert_passing(machine, task_id, "a correct script next to ~/re.py, ~/json.py, ... in the home folder")


@pytest.mark.docker
def test_the_check_leaves_the_student_home_and_the_files_unchanged(machine):
    """Hidden fixtures must not litter the student's home or rewrite the student's work."""
    for task_id in SCRIPT_TASKS:
        _setup(machine, task_id)
        _solve(machine, task_id)
        listing = "cd ~ && find . -xdev -type f -not -name '*.pyc' | sort | xargs -d '\\n' sha256sum"
        before = _student(machine, listing).stdout
        _assert_passing(machine, task_id, "the solution")
        after = _student(machine, listing).stdout
        assert before == after, f"the check of {task_id} changed the student's home folder"


# ---------------------------------------------------------------- docker: hidden fixtures (D191, D52)

PROBE = (
    "import os\nimport sys\n"
    "def _seen():\n"
    "    names = []\n"
    "    for x in sys.argv[1:]:\n"
    "        if os.path.isdir(x):\n"
    "            for base, dirs, files in os.walk(x):\n"
    "                names += [os.path.relpath(os.path.join(base, n), x) for n in dirs + files]\n"
    "        elif os.path.isfile(x):\n"
    "            names.append(open(x).read()[:3000])\n"
    "    return sorted(names)\n"
    "open('/tmp/seen687', 'a').write(repr(_seen()) + '\\n')"
)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_the_check_runs_the_script_on_several_new_hidden_fixtures_every_time(machine, task_id, script):
    _setup(machine, task_id)
    _student(machine, _write_script(script, _with(script, before=PROBE)))
    visible = _student(
        machine, "cd ~ && find downloads documents data scratch -mindepth 1 -printf '%f\\n' 2>/dev/null; head -3 app.log"
    ).stdout.split("\n")
    visible = [v for v in visible if v.strip()]
    runs = []
    for _ in range(2):
        _student(machine, "rm -f /tmp/seen687")
        _assert_passing(machine, task_id, "the solution with a probe")
        seen = _student(machine, "cat /tmp/seen687").stdout.splitlines()
        assert seen, f"the check of {task_id} never ran ~/{script}"
        runs.append(seen)
    assert len(set(runs[0])) >= 2, "the check must try the script on more than one fixture state"
    assert set(runs[0]) != set(runs[1]), "the hidden fixtures must be new on every check run (random)"
    blob = "\n".join(runs[0] + runs[1])
    for v in visible:
        assert repr(v)[1:-1] not in blob, f"the hidden fixtures reuse the visible data ({v!r})"


def _cheat_body(machine: str, script: str) -> str:
    """A lookup table of the visible setup data: it can only work on the files the student sees."""
    if script == "organize.py":
        names = _student(machine, "ls -1 ~/downloads").stdout.split("\n")
        table = {n: (n.rsplit(".", 1)[1] if "." in n else "other") for n in names if n}
        return (
            f"import os\nimport sys\nT = {table!r}\nd = sys.argv[1]\n"
            "for n, f in T.items():\n    p = os.path.join(d, n)\n    if os.path.isfile(p):\n"
            "        os.makedirs(os.path.join(d, f), exist_ok=True)\n        os.rename(p, os.path.join(d, f, n))"
        )
    if script == "rename.py":
        rows = _student(machine, "cd ~/documents && stat -c '%Y %n' *.txt").stdout.splitlines()
        table = {}
        for row in rows:
            ts, name = row.split(" ", 1)
            table[name] = time.strftime("%Y-%m-%d", time.gmtime(int(ts))) + "_" + name
        return (
            f"import os\nimport sys\nT = {table!r}\nd = sys.argv[1]\n"
            "for n, m in T.items():\n    if os.path.isfile(os.path.join(d, n)):\n"
            "        os.rename(os.path.join(d, n), os.path.join(d, m))"
        )
    if script == "cleanup.py":
        old = _student(machine, "cd ~/scratch && find . -type f -mtime +7 -printf '%f\\n'").stdout.split("\n")
        return (
            f"import os\nimport sys\nOLD = {[n for n in old if n]!r}\nif '--dry-run' not in sys.argv:\n"
            "    for base, dirs, files in os.walk(sys.argv[-1]):\n        for n in files:\n"
            "            if n in OLD:\n                os.remove(os.path.join(base, n))"
        )
    # disk_report.py and log_summary.py: bake the printed answer for the visible data
    _student(machine, _write_script(script, REFERENCE[script]))
    arg = "data" if script == "disk_report.py" else "app.log"
    out = _run(machine, f"python3 {script} {arg}")[0]
    return f"print({out.rstrip()!r})"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_lookup_table_of_the_visible_files_fails_on_the_hidden_fixture(machine, task_id, script):
    _setup(machine, task_id)
    body = _cheat_body(machine, script)
    _student(machine, _write_script(script, body))
    _assert_failing_with_hints(machine, task_id, "for a lookup table of the visible data")


# ---------------------------------------------------------------- docker: the solutions behave


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_solution_scripts_do_what_the_issue_says_on_fixtures_of_the_exam(machine, task_id, script):
    _setup(machine, task_id)
    _solve(machine, task_id)
    assert _oracle(machine, script) == "OK", f"{script} of the solution is wrong on the exam fixtures"


@pytest.mark.docker
def test_solution_scripts_report_the_visible_data_right(machine):
    _setup(machine, "04-disk-report")
    _solve(machine, "04-disk-report")
    assert _oracle(machine, "disk_report.py", "disk-at", HOME + "/data") == "OK"
    _setup(machine, "05-log-summary")
    _solve(machine, "05-log-summary")
    assert _oracle(machine, "log_summary.py", "log-at", HOME + "/app.log") == "OK"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_plain_reference_implementation_passes(machine, task_id, script):
    _alternative(machine, script, REFERENCE[script], "a plain implementation")
    assert _oracle(machine, script) == "OK", "the exam's own reference disagrees with the contract"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_script_that_forgets_to_print_is_told_so_where_output_is_expected(machine, task_id, script):
    if script not in PRINTING:
        pytest.skip("this script's result is a changed folder, not printed text")
    _setup(machine, task_id)
    _student(machine, _write_script(script, "import sys"))
    res, parsed = _assert_failing_with_hints(machine, task_id, "for a script that prints nothing")
    assert any(w in _hints(parsed) for w in ("print", "output", "nothing")), (
        f"the hint must tell the student the script printed nothing:\n{res.stdout}"
    )


# ---------------------------------------------------------------- docker: organize


@pytest.mark.docker
def test_organize_near_misses_fail_and_the_trap_hint_names_the_extension(machine):
    trap = {
        "crashes on the file with no extension": (
            "import os\nimport sys\nd = sys.argv[1]\nfor n in os.listdir(d):\n"
            "    p = os.path.join(d, n)\n    if os.path.isfile(p):\n"
            "        ext = n.rsplit('.', 1)[1]\n"
            "        os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "        os.rename(p, os.path.join(d, ext, n))"
        ),
        "leaves the file with no extension at the top": (
            "import os\nimport sys\nd = sys.argv[1]\nfor n in os.listdir(d):\n"
            "    p = os.path.join(d, n)\n    if os.path.isfile(p) and '.' in n:\n"
            "        ext = n.split('.')[-1]\n"
            "        os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "        os.rename(p, os.path.join(d, ext, n))"
        ),
        "puts the file with no extension in a folder called noext": (
            "import os\nimport sys\nd = sys.argv[1]\nfor n in os.listdir(d):\n"
            "    p = os.path.join(d, n)\n    if os.path.isfile(p):\n"
            "        ext = n.split('.')[-1] if '.' in n else 'noext'\n"
            "        os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "        os.rename(p, os.path.join(d, ext, n))"
        ),
    }
    for why, body in trap.items():
        res, parsed = _near_miss(machine, "organize.py", body, why)
        assert "extension" in _hints(parsed), f"the hint must mention the extension ({why}):\n{res.stdout}"
    head = "import os\nimport sys\nd = sys.argv[1]\nfor n in os.listdir(d):\n    p = os.path.join(d, n)\n"
    for why, body in {
        "copies instead of moves": (
            head + "    if os.path.isfile(p):\n        ext = os.path.splitext(n)[1].lstrip('.') or 'other'\n"
            "        os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "        open(os.path.join(d, ext, n), 'wb').write(open(p, 'rb').read())"
        ),
        "moves the folders as well": (
            head + "    ext = os.path.splitext(n)[1].lstrip('.') or 'other'\n"
            "    os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "    os.rename(p, os.path.join(d, ext, n))"
        ),
        "keeps the dot in the folder name": (
            head + "    if os.path.isfile(p):\n        ext = os.path.splitext(n)[1] or 'other'\n"
            "        os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "        os.rename(p, os.path.join(d, ext, n))"
        ),
        "upper-cases the folder name": (
            head + "    if os.path.isfile(p):\n        ext = (os.path.splitext(n)[1].lstrip('.') or 'other').upper()\n"
            "        os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "        os.rename(p, os.path.join(d, ext, n))"
        ),
        "uses everything after the first dot": (
            head + "    if os.path.isfile(p):\n        ext = n.split('.', 1)[1] if '.' in n else 'other'\n"
            "        os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "        os.rename(p, os.path.join(d, ext, n))"
        ),
        "empties the files while moving": (
            head + "    if os.path.isfile(p):\n        ext = os.path.splitext(n)[1].lstrip('.') or 'other'\n"
            "        os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "        open(os.path.join(d, ext, n), 'w').close()\n        os.remove(p)"
        ),
        "only sorts what is in the folder `downloads` of the home": (
            "import os\nimport sys\nd = os.path.expanduser('~/downloads')\nfor n in os.listdir(d):\n"
            "    p = os.path.join(d, n)\n    if os.path.isfile(p):\n"
            "        ext = os.path.splitext(n)[1].lstrip('.') or 'other'\n"
            "        os.makedirs(os.path.join(d, ext), exist_ok=True)\n"
            "        os.rename(p, os.path.join(d, ext, n))"
        ),
        "prints a report and moves nothing": (
            head + "    print(n, os.path.splitext(n)[1])"
        ),
    }.items():
        _near_miss(machine, "organize.py", body, why)


@pytest.mark.docker
def test_organize_equally_correct_implementations_pass(machine):
    _alternative(
        machine, "organize.py",
        "import os\nimport sys\nroot = sys.argv[1]\n"
        "for e in list(os.scandir(root)):\n"
        "    if e.is_file():\n"
        "        name = e.name\n"
        "        ext = name[name.rindex('.') + 1:] if '.' in name else 'other'\n"
        "        os.makedirs(os.path.join(root, ext), exist_ok=True)\n"
        "        os.replace(e.path, os.path.join(root, ext, name))",
        "an os.scandir version with a fallback",
    )
    _alternative(
        machine, "organize.py",
        "import sys\nfrom pathlib import Path\nroot = Path(sys.argv[1])\n"
        "for f in list(root.iterdir()):\n"
        "    if f.is_file():\n"
        "        folder = root / (f.suffix[1:] if f.suffix else 'other')\n"
        "        folder.mkdir(exist_ok=True)\n"
        "        f.rename(folder / f.name)",
        "a pathlib version",
    )


# ---------------------------------------------------------------- docker: rename


@pytest.mark.docker
def test_rename_near_misses_fail(machine):
    head = "import os\nimport sys\nimport time\nd = sys.argv[1]\nfor n in os.listdir(d):\n    p = os.path.join(d, n)\n"
    day = "time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(p)))"
    for why, body in {
        "uses today's date": (
            head + "    if os.path.isfile(p) and n.endswith('.txt'):\n"
            "        os.rename(p, os.path.join(d, time.strftime('%Y-%m-%d') + '_' + n))"
        ),
        "has no underscore": (
            head + f"    if os.path.isfile(p) and n.endswith('.txt'):\n        os.rename(p, os.path.join(d, {day} + '-' + n))"
        ),
        "writes the day first": (
            head + "    if os.path.isfile(p) and n.endswith('.txt'):\n"
            "        s = time.strftime('%d-%m-%Y', time.localtime(os.path.getmtime(p)))\n"
            "        os.rename(p, os.path.join(d, s + '_' + n))"
        ),
        "renames every file": (
            head + f"    if os.path.isfile(p):\n        os.rename(p, os.path.join(d, {day} + '_' + n))"
        ),
        "renames a folder that is named like a .txt file": (
            head + f"    if n.endswith('.txt'):\n        os.rename(p, os.path.join(d, {day} + '_' + n))"
        ),
        "goes into the sub-folders": (
            "import os\nimport sys\nimport time\n"
            "for base, dirs, files in os.walk(sys.argv[1]):\n    for n in files:\n"
            "        p = os.path.join(base, n)\n        if n.endswith('.txt'):\n"
            "            s = time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(p)))\n"
            "            os.rename(p, os.path.join(base, s + '_' + n))"
        ),
        "matches .txt anywhere in the name": (
            head + f"    if os.path.isfile(p) and '.txt' in n:\n        os.rename(p, os.path.join(d, {day} + '_' + n))"
        ),
        "copies instead of renaming": (
            head + "    if os.path.isfile(p) and n.endswith('.txt'):\n"
            f"        open(os.path.join(d, {day} + '_' + n), 'wb').write(open(p, 'rb').read())"
        ),
        "puts the date after the name": (
            head + f"    if os.path.isfile(p) and n.endswith('.txt'):\n        os.rename(p, os.path.join(d, n[:-4] + '_' + {day} + '.txt'))"
        ),
        "only knows the folder `documents`": (
            "import os\nimport time\nd = os.path.expanduser('~/documents')\nfor n in os.listdir(d):\n"
            "    p = os.path.join(d, n)\n    if os.path.isfile(p) and n.endswith('.txt'):\n"
            f"        os.rename(p, os.path.join(d, {day} + '_' + n))"
        ),
    }.items():
        _near_miss(machine, "rename.py", body, why)


@pytest.mark.docker
def test_rename_equally_correct_implementations_pass(machine):
    _alternative(
        machine, "rename.py",
        "import datetime\nimport os\nimport sys\nd = sys.argv[1]\n"
        "for e in list(os.scandir(d)):\n"
        "    if e.is_file() and e.name.endswith('.txt'):\n"
        "        day = datetime.date.fromtimestamp(e.stat().st_mtime).isoformat()\n"
        "        os.rename(e.path, os.path.join(d, f'{day}_{e.name}'))",
        "datetime.date.fromtimestamp",
    )
    _alternative(
        machine, "rename.py",
        "import sys\nimport time\nfrom pathlib import Path\n"
        "for f in sorted(Path(sys.argv[1]).glob('*.txt')):\n"
        "    if f.is_file():\n"
        "        f.rename(f.with_name(time.strftime('%Y-%m-%d', time.gmtime(f.stat().st_mtime)) + '_' + f.name))",
        "pathlib and gmtime",
    )


# ---------------------------------------------------------------- docker: disk_report


@pytest.mark.docker
def test_disk_report_near_misses_fail(machine):
    walk = (
        "import os\nimport sys\nroot = sys.argv[1]\nfound = []\n"
        "for base, dirs, files in os.walk(root):\n    for n in files:\n"
        "        p = os.path.join(base, n)\n        found.append((os.path.getsize(p), os.path.relpath(p, root)))\n"
    )
    for why, body in {
        "also lists folders (a du -a style report)": (
            "import os\nimport sys\nroot = sys.argv[1]\nfound = []\n"
            "for base, dirs, files in os.walk(root):\n    for n in dirs + files:\n"
            "        p = os.path.join(base, n)\n"
            "        total = sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(p) for f in fs) if os.path.isdir(p) else os.path.getsize(p)\n"
            "        found.append((total, os.path.relpath(p, root)))\n"
            "found.sort(key=lambda t: -t[0])\nfor s, r in found[:5]:\n    print(s, r)"
        ),
        "does not go into sub-folders": (
            "import os\nimport sys\nroot = sys.argv[1]\n"
            "found = [(os.path.getsize(os.path.join(root, n)), n) for n in os.listdir(root) if os.path.isfile(os.path.join(root, n))]\n"
            "found.sort(key=lambda t: -t[0])\nfor s, r in found[:5]:\n    print(s, r)"
        ),
        "lists the smallest five": walk + "found.sort(key=lambda t: t[0])\nfor s, r in found[:5]:\n    print(s, r)",
        "lists three": walk + "found.sort(key=lambda t: -t[0])\nfor s, r in found[:3]:\n    print(s, r)",
        "lists ten": walk + "found.sort(key=lambda t: -t[0])\nfor s, r in found[:10]:\n    print(s, r)",
        "sorts by name": walk + "found.sort(key=lambda t: t[1])\nfor s, r in found[:5]:\n    print(s, r)",
        "shows kilobytes": walk + "found.sort(key=lambda t: -t[0])\nfor s, r in found[:5]:\n    print(s // 1024, r)",
        "has no sizes": walk + "found.sort(key=lambda t: -t[0])\nfor s, r in found[:5]:\n    print(r)",
        "has no names": walk + "found.sort(key=lambda t: -t[0])\nfor s, r in found[:5]:\n    print(s)",
        "ascending order": walk + "found.sort(key=lambda t: -t[0])\nfor s, r in reversed(found[:5]):\n    print(s, r)",
        "writes a file instead of printing": (
            walk + "found.sort(key=lambda t: -t[0])\n"
            "with open('report.txt', 'w') as fh:\n    for s, r in found[:5]:\n        fh.write(f'{s} {r}\\n')"
        ),
        "only knows the folder `data`": (
            "import os\nroot = os.path.expanduser('~/data')\nfound = []\n"
            "for base, dirs, files in os.walk(root):\n    for n in files:\n"
            "        p = os.path.join(base, n)\n        found.append((os.path.getsize(p), os.path.relpath(p, root)))\n"
            "found.sort(key=lambda t: -t[0])\nfor s, r in found[:5]:\n    print(s, r)"
        ),
    }.items():
        _near_miss(machine, "disk_report.py", body, why)


@pytest.mark.docker
def test_disk_report_equally_correct_implementations_pass(machine):
    _alternative(
        machine, "disk_report.py",
        "import os\nimport sys\nroot = sys.argv[1]\nfound = []\n"
        "def walk(d):\n"
        "    for e in os.scandir(d):\n"
        "        if e.is_dir(follow_symlinks=False):\n            walk(e.path)\n"
        "        elif e.is_file():\n            found.append((e.stat().st_size, os.path.relpath(e.path, root)))\n"
        "walk(root)\n"
        "for size, rel in sorted(found, reverse=True)[:5]:\n    print(f'{size}\\t{rel}')",
        "a recursive scandir with tab separators",
    )
    _alternative(
        machine, "disk_report.py",
        "import heapq\nimport os\nimport sys\nroot = sys.argv[1]\n"
        "pairs = ((os.path.getsize(os.path.join(b, f)), os.path.relpath(os.path.join(b, f), root))"
        " for b, _, fs in os.walk(root) for f in fs)\n"
        "for size, rel in heapq.nlargest(5, pairs):\n    print(size, rel)",
        "heapq.nlargest",
    )


# ---------------------------------------------------------------- docker: log_summary


@pytest.mark.docker
def test_log_summary_near_misses_fail(machine):
    start = "import sys\ndays = {}\nfor line in open(sys.argv[1]):\n    f = line.split()\n"
    out = (
        "for day in {order}:\n    c = days[day]\n"
        "    print(day, 'ERROR=%d' % c['ERROR'], 'WARN=%d' % c['WARN'], 'INFO=%d' % c['INFO'])"
    )

    def build(cond: str, order: str = "sorted(days)", key: str = "f[2]") -> str:
        return (
            start + f"    if len(f) >= 3 and {cond}:\n"
            f"        c = days.setdefault(f[0], {{'ERROR': 0, 'WARN': 0, 'INFO': 0}})\n"
            f"        c[{key}] += 1\n" + out.format(order=order)
        )

    for why, body in {
        "counts WARNING as WARN": build(
            "f[2].startswith('WARN') or f[2] in ('ERROR', 'INFO')",
            key="('WARN' if f[2].startswith('WARN') else f[2])",
        ),
        "counts error in lower case as ERROR": build(
            "f[2].upper() in ('ERROR', 'WARN', 'INFO')", key="f[2].upper()"
        ),
        "counts the word anywhere in the line": (
            start + "    for k in ('ERROR', 'WARN', 'INFO'):\n        if k in line:\n"
            "            c = days.setdefault(f[0], {'ERROR': 0, 'WARN': 0, 'INFO': 0})\n            c[k] += 1\n"
            + out.format(order="sorted(days)")
        ),
        "does not sort the days": build("f[2] in ('ERROR', 'WARN', 'INFO')", order="days"),
        "sorts the days newest first": build("f[2] in ('ERROR', 'WARN', 'INFO')", order="sorted(days, reverse=True)"),
        "prints days that have only other levels": (
            start + "    if len(f) >= 3:\n"
            "        c = days.setdefault(f[0], {'ERROR': 0, 'WARN': 0, 'INFO': 0})\n"
            "        if f[2] in c:\n            c[f[2]] += 1\n" + out.format(order="sorted(days)")
        ),
        "leaves out the zero counters": (
            start + "    if len(f) >= 3 and f[2] in ('ERROR', 'WARN', 'INFO'):\n"
            "        c = days.setdefault(f[0], {})\n        c[f[2]] = c.get(f[2], 0) + 1\n"
            "for day in sorted(days):\n    print(day, *['%s=%d' % (k, v) for k, v in days[day].items()])"
        ),
        "one total for the whole file": (
            "import sys\nc = {'ERROR': 0, 'WARN': 0, 'INFO': 0}\nfor line in open(sys.argv[1]):\n"
            "    f = line.split()\n    if len(f) >= 3 and f[2] in c:\n        c[f[2]] += 1\n"
            "print('total', 'ERROR=%d' % c['ERROR'], 'WARN=%d' % c['WARN'], 'INFO=%d' % c['INFO'])"
        ),
        "puts the counters in another order": (
            start + "    if len(f) >= 3 and f[2] in ('ERROR', 'WARN', 'INFO'):\n"
            "        c = days.setdefault(f[0], {'ERROR': 0, 'WARN': 0, 'INFO': 0})\n        c[f[2]] += 1\n"
            "for day in sorted(days):\n    c = days[day]\n"
            "    print(day, 'INFO=%d' % c['INFO'], 'WARN=%d' % c['WARN'], 'ERROR=%d' % c['ERROR'])"
        ),
        "uses a colon instead of =": (
            start + "    if len(f) >= 3 and f[2] in ('ERROR', 'WARN', 'INFO'):\n"
            "        c = days.setdefault(f[0], {'ERROR': 0, 'WARN': 0, 'INFO': 0})\n        c[f[2]] += 1\n"
            "for day in sorted(days):\n    c = days[day]\n"
            "    print(day, 'ERROR:%d' % c['ERROR'], 'WARN:%d' % c['WARN'], 'INFO:%d' % c['INFO'])"
        ),
        "a fixed answer": "print('2024-03-05 ERROR=2 WARN=0 INFO=7')",
        "reads ~/app.log whatever the argument": (
            "import os\ndays = {}\nfor line in open(os.path.expanduser('~/app.log')):\n    f = line.split()\n"
            "    if len(f) >= 3 and f[2] in ('ERROR', 'WARN', 'INFO'):\n"
            "        c = days.setdefault(f[0], {'ERROR': 0, 'WARN': 0, 'INFO': 0})\n        c[f[2]] += 1\n"
            + out.format(order="sorted(days)")
        ),
    }.items():
        _near_miss(machine, "log_summary.py", body, why)


@pytest.mark.docker
def test_log_summary_equally_correct_implementations_pass(machine):
    _alternative(
        machine, "log_summary.py",
        "import sys\nfrom collections import Counter, defaultdict\n"
        "days = defaultdict(Counter)\n"
        "with open(sys.argv[1]) as fh:\n    for line in fh:\n"
        "        parts = line.split(None, 3)\n"
        "        if len(parts) >= 3 and parts[2] in ('ERROR', 'WARN', 'INFO'):\n"
        "            days[parts[0]][parts[2]] += 1\n"
        "for day, c in sorted(days.items()):\n"
        "    print(f\"{day} ERROR={c['ERROR']} WARN={c['WARN']} INFO={c['INFO']}\")",
        "Counter and defaultdict",
    )
    _alternative(
        machine, "log_summary.py",
        "import re\nimport sys\n"
        "pat = re.compile(r'^(\\d{4}-\\d\\d-\\d\\d) \\S+ (ERROR|WARN|INFO)(?:\\s|$)')\n"
        "days = {}\n"
        "for line in open(sys.argv[1]):\n"
        "    m = pat.match(line)\n"
        "    if m:\n        d = days.setdefault(m.group(1), [0, 0, 0])\n"
        "        d[['ERROR', 'WARN', 'INFO'].index(m.group(2))] += 1\n"
        "for day in sorted(days):\n    print(day, 'ERROR=%d WARN=%d INFO=%d' % tuple(days[day]))",
        "a regular expression",
    )


# ---------------------------------------------------------------- docker: cleanup


def _clean_script(cond: str = "age > days * 86400", dry: str = "dry", walk: str = "all", dirs: str = "") -> str:
    head = (
        "import os\nimport sys\nimport time\n"
        "args = sys.argv[1:]\ndry = '--dry-run' in args\n"
        "days = int(args[args.index('--days') + 1])\n"
        "rest = [a for i, a in enumerate(args) if a not in ('--dry-run', '--days')"
        " and not (i and args[i - 1] == '--days')]\nroot = rest[0]\n"
    )
    if walk == "all":
        loop = (
            "for base, subs, files in os.walk(root):\n    for n in files:\n"
            "        p = os.path.join(base, n)\n"
        )
        pad = "        "
    else:
        loop = "for n in os.listdir(root):\n    if True:\n        base = root\n        p = os.path.join(root, n)\n        if not os.path.isfile(p):\n            continue\n"
        pad = "        "
    body = (
        f"{pad}age = time.time() - os.path.getmtime(p)\n"
        f"{pad}if {cond}:\n{pad}    if not ({dry}):\n{pad}        os.remove(p)\n"
    )
    return head + loop + body + dirs


@pytest.mark.docker
def test_cleanup_dry_run_that_deletes_anything_fails_and_the_hint_names_it(machine):
    res, parsed = _near_miss(machine, "cleanup.py", _clean_script(dry="False"), "a --dry-run that is ignored")
    assert "dry" in _hints(parsed), f"the hint must name --dry-run:\n{res.stdout}"
    first_only = (
        "import os\nimport sys\nimport time\nargs = sys.argv[1:]\ndry = '--dry-run' in args\n"
        "days = int(args[args.index('--days') + 1])\nroot = args[-1]\ndone = False\n"
        "for base, subs, files in os.walk(root):\n    for n in files:\n        p = os.path.join(base, n)\n"
        "        if time.time() - os.path.getmtime(p) > days * 86400:\n"
        "            if not dry or not done:\n                os.remove(p)\n                done = True"
    )
    res, parsed = _near_miss(machine, "cleanup.py", first_only, "a --dry-run that deletes the first old file")
    assert "dry" in _hints(parsed), f"the hint must name --dry-run:\n{res.stdout}"


@pytest.mark.docker
def test_cleanup_age_and_scope_near_misses_fail(machine):
    for why, body in {
        "counts whole days only (a file 7 days and 30 minutes old stays)": _clean_script(cond="int(age // 86400) > days"),
        "rounds the age to days": _clean_script(cond="round(age / 86400) > days"),
        "deletes a day too early": _clean_script(cond="age > (days - 1) * 86400"),
        "deletes a day too late": _clean_script(cond="age > (days + 1) * 86400"),
        "always uses 7 days": _clean_script(cond="age > 7 * 86400"),
        "deletes the young files instead": _clean_script(cond="age <= days * 86400"),
        "keeps the files that have no extension": _clean_script(cond="age > days * 86400 and '.' in n"),
        "judges by the access time": _clean_script(cond="time.time() - os.path.getatime(p) > days * 86400"),
        "does not go into sub-folders": _clean_script(walk="top"),
        "prints but never deletes": _clean_script(dry="True"),
        "removes old empty folders too": _clean_script(
            dirs=(
                "for base, subs, files in os.walk(root, topdown=False):\n    for s in subs:\n"
                "        p = os.path.join(base, s)\n"
                "        if time.time() - os.path.getmtime(p) > days * 86400 and not dry:\n"
                "            try:\n                os.rmdir(p)\n            except OSError:\n                pass\n"
            )
        ),
        "deletes everything": _clean_script(cond="True"),
        "only knows the folder `scratch`": (
            _clean_script().replace("root = rest[0]", "root = os.path.expanduser('~/scratch')")
        ),
    }.items():
        _near_miss(machine, "cleanup.py", body, why)


@pytest.mark.docker
def test_cleanup_equally_correct_implementations_pass(machine):
    _alternative(
        machine, "cleanup.py",
        "import argparse\nimport os\nimport time\n"
        "ap = argparse.ArgumentParser()\nap.add_argument('--days', type=int, required=True)\n"
        "ap.add_argument('--dry-run', action='store_true')\nap.add_argument('folder')\n"
        "a = ap.parse_args()\n"
        "limit = time.time() - a.days * 24 * 60 * 60\n"
        "for base, _, files in os.walk(a.folder):\n"
        "    for n in files:\n"
        "        p = os.path.join(base, n)\n"
        "        if os.stat(p).st_mtime < limit:\n"
        "            print('would delete' if a.dry_run else 'deleting', p)\n"
        "            if not a.dry_run:\n                os.unlink(p)",
        "argparse and os.walk",
    )
    _alternative(
        machine, "cleanup.py",
        "import os\nimport sys\nimport time\n"
        "days, dry, root = None, False, None\n"
        "it = iter(sys.argv[1:])\n"
        "for a in it:\n"
        "    if a == '--days':\n        days = int(next(it))\n"
        "    elif a == '--dry-run':\n        dry = True\n"
        "    else:\n        root = a\n"
        "def sweep(folder):\n"
        "    for e in list(os.scandir(folder)):\n"
        "        if e.is_dir(follow_symlinks=False):\n            sweep(e.path)\n"
        "        elif time.time() - e.stat().st_mtime > days * 86400:\n"
        "            if dry:\n                sys.stderr.write('dry: ' + e.path + '\\n')\n"
        "            else:\n                os.remove(e.path)\n"
        "sweep(root)",
        "a hand-written flag loop and a recursive scandir",
    )
