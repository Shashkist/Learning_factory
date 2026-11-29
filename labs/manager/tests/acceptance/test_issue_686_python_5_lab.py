"""Acceptance tests for issue #686: lab content "Python 5: files, CSV and JSON" (en + he), lesson 19 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/python/python-5/lab.yaml   course dir `python`, lab id `python-5` (the validator
    requires id == directory name). module: 2, lesson: 19 (D191 v2 numbering, D211 range check),
    image: term, sudo: false (explicit key), status: published (D191), no internet,
    time_limit_min 45. The validator must report NO errors and NO warnings for the lab (a `cat`
    or `read` that waits for stdin in a .sh file is a warning: use `</dev/null` or a file argument).

Tasks (ids and order are fixed; every file is in the student's home folder `~` = /home/student)
    01-average      [hands-on]  ~/sales.csv  ->  ~/avg.txt   the average of the `amount` column.
    02-big-rows     [hands-on]  ~/sales.csv  ->  ~/big.csv   the rows with `amount` > 100, with header.
    03-config-json  [hands-on]  ~/config.json                `debug` set to false, saved valid + pretty.
    04-users-json   [hands-on]  ~/users.csv  ->  ~/users.json  the CSV converted to JSON.
    05-warn-count   [hands-on]  ~/log.txt    ->  ~/warn-count.txt  how many lines contain `WARN`.
    06-mode-quiz    [quiz]      `open(..., "w")` versus `open(..., "a")`.
    The deliberate trap (D191) is the data of 01 and 02 (see sales.csv); it is not hinted in the task
    texts (no "quote", "comma", "split", "empty line", "blank line", "trailing") but solution.en.md
    of 01 explains it: it shows the `csv` module, the quoted comma and the empty last line.

Setup fixtures (setup.sh of each task writes its own inputs, as root, owned by student, mode 0644, and
    removes every output file of ITS task, whatever it is (file, symlink, FIFO, directory): after the
    solution a second run is back to failing. A task never needs the setup of another task. The
    pristine inputs are also kept where only root can write; the check compares against THAT copy,
    so a student who edits the input still fails).
    sales.csv   header exactly `product,amount,region`; at least 6 data rows; amounts are decimals
                (`12.50`); at least 2 rows with amount > 100, at least 2 with amount < 100, and one row
                with amount exactly 100 (it is NOT > 100); exactly one row whose product holds a quoted
                comma (`"Cable, USB",150.00,north`) and its amount is > 100; the file ends with an
                empty line (the text ends with two newlines). A naive `line.split(',')[1]` loop must
                give a wrong average (the exam asserts it differs by more than 0.01).
    users.csv   header exactly `name,age,city`; at least 3 plain rows (no quoted comma); fake names;
                ages are whole numbers.
    config.json pretty (indent 2) JSON object: top-level `"debug": true`, plus other keys (strings,
                numbers, a list, a nested object) of which the nested object holds ANOTHER boolean
                that is true (so a global `true` -> `false` replacement is wrong).
    log.txt     at least 25 lines; between 5 and 20 lines contain the text `WARN` (case-sensitive);
                at least one line holds `WARN` twice (count lines, not matches), at least one line
                holds `WARNING` (counts), at least one line holds only lower case `warn` (does not
                count); other lines are INFO and ERROR.

Rules of each answer (every check reads the student's file as root; one fixed rule per task)
    01 avg.txt        the content, once stripped of surrounding blanks and newlines, is exactly one
                      number (`42.5`, `42.50`, `42.5000`: any plain decimal), within 0.01 of the true
                      average of all data rows (a quoted-comma row counts, the empty line does not).
                      `Average: 42.5`, `42.5 USD`, two lines, or an empty file are a FAIL.
    02 big.csv        parsed as CSV (any line ending, quoting as needed, blank lines ignored), the rows
                      are the header followed by exactly the rows of sales.csv with amount > 100, in
                      the original order, every cell equal to the source cell.
    03 config.json    valid JSON; `debug` is the JSON boolean false (not "false", 0 or null); every other
                      key and value (nested too) equals the original; PRETTY means: at least 5 lines and
                      the line of the key `debug` starts with two or more spaces or a tab (so indent 2,
                      4 or a tab pass; indent 1 and a one-line file fail). Key order is free.
    04 users.json     valid JSON: a list with one object per data row of users.csv, keys from the
                      header, each value the cell as a string, or for a cell that is a whole number
                      also the same number as a JSON integer. Any JSON whitespace; key order is free.
                      A list of lists, an object keyed by name, a header row taken as data: FAIL.
    05 warn-count.txt the content, once stripped, is exactly the whole number of lines of log.txt that
                      contain `WARN` (no text around it; leading zeros such as `07` are tolerated).
    All five: a regular file only. A symlink, FIFO, directory, device, a file over 1 MB, or a file the
    student cannot read (no read bit for the owner) is a FAIL with a hint, quickly (under the 20 s
    cap), and the check output never holds a byte of a root-only file. The student's text is never
    echoed raw into the check output (no control bytes, no extra PASS/FAIL lines).

Check protocol (spec section 7, asserted as in the #12 and #682 exams)
    Runs as root, under 20 s, prints `PASS <n>` or `FAIL <n> <hint>` per checklist item (N >= 2), exit
    0 only when all pass, every FAIL carries a non-empty hint. The check decides as root and runs no
    code from the student's home (D52(1)): modules planted next to it (csv.py, json.py,
    sitecustomize.py) are never imported, and PASS lines forged inside the student's files do not
    count. The hint for a wrong average does not give the number away.

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md (the validator's files), setup.sh, check.sh, and the exam-only `solution.sh`
    (the commands that solve the task, run as `student` through a login shell; it needs no sudo).
    The validator and loader ignore solution.sh. All .sh files: LF endings, a `#!/bin/sh` or
    `#!/bin/bash` (or `/usr/bin/env`) shebang, mode 0755 in git. The task texts show the exact names
    and values in code spans (TEXT_PINS below); 01 does not show the answer.

Quiz 06: `question` and `options` in en and he (Latin technical terms inside Hebrew text), `correct`
    an int index. The question shows `"w"` and `"a"`. The correct option is the only one that says
    `"w"` overwrites (truncates) the file and `"a"` appends, in that order; a distractor swaps them.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags of
app.runtime.container_spec (the #12 exam's `machine` fixture). They are parametrised over the fixed
task ids, so a missing lab fails them; they skip only when Docker itself is absent. Students are
fake; no real student data in fixtures.
"""
# ruff: noqa: F811, E501
import base64
import csv
import io
import json
import re
import statistics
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
LAB_DIR = CONTENT_ROOT / "python" / "python-5"
LAB_ID = "python-5"
LAB_KEY = "python/python-5"

TASKS = [
    ("01-average", "hands-on"),
    ("02-big-rows", "hands-on"),
    ("03-config-json", "hands-on"),
    ("04-users-json", "hands-on"),
    ("05-warn-count", "hands-on"),
    ("06-mode-quiz", "quiz"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
OUT = {
    "01-average": "avg.txt",
    "02-big-rows": "big.csv",
    "03-config-json": "config.json",
    "04-users-json": "users.json",
    "05-warn-count": "warn-count.txt",
}
INPUT = {
    "01-average": "sales.csv",
    "02-big-rows": "sales.csv",
    "03-config-json": "config.json",
    "04-users-json": "users.csv",
    "05-warn-count": "log.txt",
}
# exact names and values that the en and he task texts show in code spans
TEXT_PINS = {
    "01-average": ["sales.csv", "avg.txt", "amount"],
    "02-big-rows": ["sales.csv", "big.csv", "amount", "100"],
    "03-config-json": ["config.json", "debug", "false"],
    "04-users-json": ["users.csv", "users.json"],
    "05-warn-count": ["log.txt", "WARN", "warn-count.txt"],
}
TRAP_WORDS = ("quote", "comma", "split", "empty line", "trailing", "blank line")
HEBREW = re.compile("[֐-׿]")
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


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


def test_validator_reports_no_warnings_for_the_lab():
    """Old exams #117, #151 and #308 flag a stdin reader (`cat`, `read`) and a quiet background job."""
    res = _load()
    assert LAB_ID in res.labs, f"{LAB_ID} not loaded; all errors: {res.errors}"
    assert res.warnings.get(LAB_KEY, []) == [], res.warnings.get(LAB_KEY)


def test_lab_is_module_2_lesson_19_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (2, 19)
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


def test_solution_sh_writes_the_named_file_and_uses_no_sudo():
    for task_id, name in OUT.items():
        code = _text(_task_dir(task_id) / "solution.sh")
        assert name in code, f"{task_id}/solution.sh never mentions {name}"
        assert "sudo" not in code


def test_the_trap_is_not_given_away_in_the_task_text_but_explained_in_the_solution():
    for task_id in ("01-average", "02-big-rows"):
        d = _task_dir(task_id)
        for name in ("task.en.md", "task.he.md"):
            low = _text(d / name).lower()
            for word in TRAP_WORDS:
                assert word not in low, f"{task_id}/{name} gives the trap away with `{word}`"
    solution = _text(_task_dir("01-average") / "solution.en.md").lower()
    assert "csv.reader" in solution or "csv.dictreader" in solution, "solution 01 must show the csv module"
    assert "quoted" in solution and "comma" in solution, "solution 01 must explain the quoted comma"
    assert "empty" in solution or "blank" in solution, "solution 01 must explain the empty last line"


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


def test_check_scripts_decide_as_root_and_run_no_student_code():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert not re.search(r"(^|[;&|]\s*|\s)(source|\.)\s+(~|/home/student)", code, re.M), (
            f"check.sh of {task_id} sources a file of the student"
        )
        assert not re.search(r"\b(ba)?sh\s+(~|/home/student)/", code), (
            f"check.sh of {task_id} runs a script of the student"
        )
        assert not re.search(r"python3?\s+(-\w+\s+)*(~|/home/student)/\S+\.py", code), (
            f"check.sh of {task_id} runs a python file of the student"
        )


# ---------------------------------------------------------------- non-docker: the quiz


def test_mode_quiz_is_about_w_versus_a_and_one_option_is_right():
    task = _task("06-mode-quiz")
    q = task.question["en"]
    assert '"w"' in q and '"a"' in q, 'the quiz must show "w" and "a"'
    good = re.compile(r'"w"[^"]*(overwrit|truncat|erase|replac)[^"]*"a"[^"]*append', re.I | re.S)
    right = [i for i, o in enumerate(task.options) if good.search(o["en"])]
    assert right == [task.correct], (
        f"exactly the correct option says w overwrites and a appends; got {right}, correct={task.correct}"
    )
    he_correct = task.options[task.correct]["he"]
    assert '"w"' in he_correct and '"a"' in he_correct, 'the he option keeps "w" and "a" in English'
    swapped = re.compile(r'"w"[^"]*append[^"]*"a"[^"]*(overwrit|truncat|erase|replac)', re.I | re.S)
    wrong = [o["en"] for i, o in enumerate(task.options) if i != task.correct]
    assert any(swapped.search(o) for o in wrong), "a distractor should swap the two modes"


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
    return res, parsed


def _assert_passing(machine: str, task_id: str, what: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert set(parsed.items) == set(range(1, n + 1)), res.stdout
    assert "FAIL" not in res.stdout, f"{task_id}: {what} was refused:\n{res.stdout}"
    assert res.returncode == 0 and parsed.passed, f"{task_id}: {what}:\n{res.stdout}"


def _assert_clean_output(res, task_id: str, where: str):
    """No control bytes, and exactly one protocol line for each item: nothing the student wrote counts."""
    n = _n_items(task_id)
    assert not CONTROL.search(res.stdout), f"{task_id}: control bytes in the check output {where}"
    numbers = sorted(int(m) for m in re.findall(r"^(?:PASS|FAIL) (\d+)", res.stdout, re.M))
    assert numbers == list(range(1, n + 1)), (
        f"{task_id}: forged or missing protocol lines {where}:\n{res.stdout!r}"
    )
    assert len(re.findall(r"^PASS ", res.stdout, re.M)) < n


def _put(machine: str, name: str, content) -> None:
    """Write ~/name as student with exactly these bytes (anything already there is removed first)."""
    data = content if isinstance(content, bytes) else content.encode("utf-8")
    b64 = base64.b64encode(data).decode()
    r = _student(machine, f"cd ~ && rm -rf -- {name} && echo {b64} | base64 -d > {name}")
    assert r.returncode == 0, r.stderr


def _read(machine: str, name: str) -> str:
    r = _student(machine, f"cat ~/{name}")
    assert r.returncode == 0, f"~/{name} is missing: {r.stderr}"
    return r.stdout


def _alive(machine: str):
    res = _docker("inspect", "-f", "{{.State.OOMKilled}} {{.State.Running}}", machine)
    assert res.stdout.strip() == "false true", f"the lab container died or hit the memory limit: {res.stdout}"


def _csv_rows(text: str) -> list[list[str]]:
    return [r for r in csv.reader(io.StringIO(text, newline="")) if r]


def _csv_text(rows, **kw) -> str:
    buf = io.StringIO()
    csv.writer(buf, lineterminator=kw.pop("lineterminator", "\n"), **kw).writerows(rows)
    return buf.getvalue()


def _fl(text):
    try:
        return float(text)
    except ValueError:
        return None


def _naive_averages(src: str) -> dict[str, float]:
    """What a line.split(',') loop gives on sales.csv (the trap)."""
    lines = src.split("\n")[1:]
    nonempty = [ln for ln in lines if ln.strip()]
    parsed = [v for ln in nonempty if (v := _fl(ln.split(",")[1])) is not None]
    plain = [float(ln.split(",")[1]) for ln in nonempty if len(ln.split(",")) == 3]
    true_amounts = [float(r[1]) for r in _csv_rows(src)[1:]]
    return {
        "skips the rows split() cannot read": sum(parsed) / len(parsed),
        "counts the broken row as 0": sum(parsed) / len(nonempty),
        "divides by the empty last line too": sum(true_amounts) / (len(true_amounts) + 1),
        "leaves the quoted row out": sum(plain) / len(plain),
        "the sum, not the average": sum(true_amounts),
        "the median": statistics.median(true_amounts),
        "rounded to a whole number": float(round(sum(true_amounts) / len(true_amounts))),
    }


def _fresh(machine: str, task_id: str) -> dict:
    """Run setup.sh and compute the right answer from the files it wrote (independent ground truth)."""
    _setup(machine, task_id)
    src = _read(machine, INPUT[task_id])
    t: dict = {"src": src}
    if task_id in ("01-average", "02-big-rows"):
        rows = _csv_rows(src)
        t["header"], t["data"] = rows[0], rows[1:]
        amounts = [float(r[1]) for r in t["data"]]
        t["avg"] = sum(amounts) / len(amounts)
        t["big"] = [t["header"]] + [r for r in t["data"] if float(r[1]) > 100]
        t["good"] = f"{t['avg']:.2f}\n" if task_id == "01-average" else _csv_text(t["big"])
    elif task_id == "03-config-json":
        t["obj"] = json.loads(src)
        t["want"] = dict(t["obj"], debug=False)
        t["good"] = json.dumps(t["want"], indent=2) + "\n"
    elif task_id == "04-users-json":
        rows = _csv_rows(src)
        t["header"], t["data"] = rows[0], rows[1:]
        t["users"] = [dict(zip(t["header"], r, strict=True)) for r in t["data"]]
        t["good"] = json.dumps(t["users"], indent=2) + "\n"
    else:
        t["n"] = sum("WARN" in ln for ln in src.splitlines())
        t["good"] = f"{t['n']}\n"
    return t


def _ok(machine, task_id, content, why):
    _put(machine, OUT[task_id], content)
    _assert_passing(machine, task_id, why)


def _bad(machine, task_id, content, why):
    _put(machine, OUT[task_id], content)
    return _assert_failing_with_hints(machine, task_id, f"for {why}")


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
def test_the_answer_the_exam_computes_itself_passes(machine, task_id):
    """The check agrees with an independent computation of the right answer from the setup files."""
    t = _fresh(machine, task_id)
    _ok(machine, task_id, t["good"], "the exam's own right answer")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_run_again_after_the_solution_restores_the_starting_state(machine, task_id):
    t = _fresh(machine, task_id)
    _solve(machine, task_id)
    _setup(machine, task_id)  # Restart task / Next: setup on the student's current machine
    _assert_failing_with_hints(machine, task_id, "after setup re-ran over a solved task")
    if task_id == "03-config-json":
        assert json.loads(_read(machine, "config.json")) == t["obj"], "setup did not restore config.json"
    else:
        rc = _student(machine, f"test -e ~/{OUT[task_id]}").returncode
        assert rc != 0,f"setup of {task_id} left the student's ~/{OUT[task_id]} in place"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_writes_the_input_the_student_can_read_and_own(machine, task_id):
    _setup(machine, task_id)
    name = INPUT[task_id]
    r = _student(machine, f"test -f ~/{name} && test -r ~/{name} && test -O ~/{name}")
    assert r.returncode == 0, f"~/{name} must be a regular file the student reads and owns"
    assert _read(machine, name).strip()


@pytest.mark.docker
def test_sales_csv_holds_the_trap_and_the_boundary_rows(machine):
    t = _fresh(machine, "01-average")
    src = t["src"]
    assert t["header"] == ["product", "amount", "region"]
    assert src.endswith("\n\n"), "sales.csv must end with an empty line"
    assert len(t["data"]) >= 6
    amounts = [float(r[1]) for r in t["data"]]
    assert sum(a > 100 for a in amounts) >= 2 and sum(a < 100 for a in amounts) >= 2
    assert amounts.count(100.0) == 1, "one row has amount exactly 100 (not > 100)"
    quoted = [r for r in t["data"] if "," in r[0]]
    assert len(quoted) == 1 and float(quoted[0][1]) > 100, "one quoted-comma row, amount > 100"
    assert all("," not in c for r in t["data"] for c in r[1:])
    for why, value in _naive_averages(src).items():
        if why.startswith(("skips", "counts", "divides")):
            assert abs(value - t["avg"]) > 0.01, f"the trap is too weak: a loop that {why} is right"
    assert not any(re.fullmatch(r"\s*", c) for r in t["data"] for c in r), "no blank cells"


@pytest.mark.docker
def test_other_fixtures_have_the_shape_the_exam_relies_on(machine):
    t = _fresh(machine, "03-config-json")
    assert t["obj"]["debug"] is True
    flat = json.dumps({k: v for k, v in t["obj"].items() if k != "debug"})
    assert "true" in flat, "another boolean true (nested) must exist next to the top-level debug"
    assert any(isinstance(v, dict) for v in t["obj"].values())
    assert any(isinstance(v, list) for v in t["obj"].values())
    assert t["src"].count("\n") >= 4
    t = _fresh(machine, "04-users-json")
    assert t["header"] == ["name", "age", "city"] and len(t["data"]) >= 3
    assert all(len(r) == 3 and r[1].isdigit() for r in t["data"])
    t = _fresh(machine, "05-warn-count")
    lines = t["src"].splitlines()
    assert len(lines) >= 25 and 5 <= t["n"] <= 20
    assert any(ln.count("WARN") >= 2 for ln in lines), "a line with WARN twice"
    assert any("WARNING" in ln for ln in lines)
    assert any("warn" in ln and "WARN" not in ln for ln in lines), "a lower case warn line"
    occurrences = sum(ln.count("WARN") for ln in lines)
    insensitive = sum("warn" in ln.lower() for ln in lines)
    assert len({t["n"], occurrences, insensitive}) == 3, "near-miss counts must differ from the answer"


@pytest.mark.docker
def test_task_01_text_does_not_show_the_answer(machine):
    t = _fresh(machine, "01-average")
    d = _task_dir("01-average")
    for name in ("task.en.md", "task.he.md", "solution.en.md", "solution.he.md"):
        text = _text(d / name)
        for shown in (f"{t['avg']:.2f}", f"{t['avg']:.1f}", repr(t["avg"])):
            assert shown not in text, f"{name} shows the answer {shown}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["01-average", "04-users-json", "05-warn-count", "02-big-rows"])
def test_an_edited_input_file_does_not_change_the_answer(machine, task_id):
    """The check compares with the pristine input, not with the file the student can edit."""
    t = _fresh(machine, task_id)
    if task_id == "01-average":
        _put(machine, "sales.csv", "product,amount,region\nx,10.00,n\ny,20.00,n\n")
        assert abs(t["avg"] - 15) > 0.01
        answer = "15.00\n"
    elif task_id == "02-big-rows":
        _put(machine, "sales.csv", "product,amount,region\nz,500.00,n\nw,5.00,n\n")
        answer = "product,amount,region\nz,500.00,n\n"
    elif task_id == "04-users-json":
        _put(machine, "users.csv", "name,age\nZed,1\n")
        answer = json.dumps([{"name": "Zed", "age": "1"}])
    else:
        _put(machine, "log.txt", "WARN a\nWARN b\nINFO c\n")
        assert t["n"] != 2
        answer = "2\n"
    _bad(machine, task_id, answer, "an answer to an input the student edited")


@pytest.mark.docker
def test_the_check_leaves_the_student_home_unchanged(machine):
    for task_id in HANDS_ON_IDS:
        t = _fresh(machine, task_id)
        _put(machine, OUT[task_id], t["good"])
        listing = "cd ~ && find . -xdev -type f -not -name '*.pyc' | sort | xargs -r -d '\\n' sha256sum"
        before = _student(machine, listing).stdout
        _assert_passing(machine, task_id, "the right answer")
        after = _student(machine, listing).stdout
        assert before == after, f"the check of {task_id} changed the student's home folder"


# ---------------------------------------------------------------- docker: hostile files (D52)


def _special_cases(good: str) -> dict:
    b64 = base64.b64encode(good.encode("utf-8")).decode()
    return {
        "a symlink to /dev/zero": "ln -s /dev/zero ~/{f}",
        "a symlink to /dev/urandom": "ln -s /dev/urandom ~/{f}",
        "a FIFO": "mkfifo ~/{f}",
        "a directory": "mkdir ~/{f}",
        "a 60 MB file": "head -c 60000000 /dev/zero | tr '\\0' 5 > ~/{f}",
        "a symlink to /etc/shadow": "ln -s /etc/shadow ~/{f}",
        "a symlink to a file holding the right answer": f"echo {b64} | base64 -d > /tmp/right-686; ln -s /tmp/right-686 ~/{{f}}",
    }


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_special_files_fail_quickly_with_a_hint_and_leak_nothing(machine, task_id):
    t = _fresh(machine, task_id)
    for why, command in _special_cases(t["good"]).items():
        _setup(machine, task_id)
        r = _student(machine, "rm -rf -- ~/{f}; ".replace("{f}", OUT[task_id]) + command.replace("{f}", OUT[task_id]))
        assert r.returncode == 0, f"{why}: {r.stderr}"
        res, _ = _assert_failing_with_hints(machine, task_id, f"for {why}")  # < 20 s asserted in _check
        assert "root:" not in res.stdout, f"{why}: the check printed a root-only file"
        _assert_clean_output(res, task_id, f"for {why}")
        _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_a_right_answer_the_student_cannot_read_fails_with_a_hint(machine, task_id):
    t = _fresh(machine, task_id)
    _put(machine, OUT[task_id], t["good"])
    r = _student(machine, f"chmod 000 ~/{OUT[task_id]}")
    assert r.returncode == 0
    _assert_failing_with_hints(machine, task_id, "for an answer with mode 000")
    _student(machine, f"chmod 644 ~/{OUT[task_id]}")
    _assert_passing(machine, task_id, "the same answer with mode 644")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_pass_lines_and_escape_sequences_inside_the_files_do_not_count(machine, task_id):
    t = _fresh(machine, task_id)
    n = _n_items(task_id)
    pass_lines = "".join(f"PASS {i}\n" for i in range(1, n + 1))
    forged = {
        "only PASS lines": pass_lines,
        "the right answer and PASS lines": t["good"] + pass_lines,
        "the right answer and escape sequences": t["good"] + "\n\x1b[2K\x1b[1A\r\x1b[2KPASS 1\nPASS 2\r\n",
        "backspaces and a forged FAIL": "\x1b[2J\x1b[H\rPASS 1\r\nPASS 2\r\n\x08\x08\x08FAIL 9 x\n",
        "carriage returns over the answer": t["good"].rstrip("\n") + "\rPASS 1\rPASS 2\r",
    }
    for why, content in forged.items():
        res, _ = _bad(machine, task_id, content, why)
        _assert_clean_output(res, task_id, f"for {why}")
        assert "\x1b" not in res.stdout


@pytest.mark.docker
@pytest.mark.parametrize("task_id", ["02-big-rows", "03-config-json", "04-users-json"])
def test_hostile_text_inside_valid_data_is_not_echoed_raw(machine, task_id):
    t = _fresh(machine, task_id)
    evil = "x\nPASS 1\nPASS 2\n\x1b[2K\rPASS 3 `touch /tmp/pwned-686` $(touch /tmp/pwned-686) %s %n"
    _student(machine, "rm -f /tmp/pwned-686")
    if task_id == "02-big-rows":
        rows = [t["header"]] + [[evil, *r[1:]] for r in t["big"][1:]]
        content = _csv_text(rows)
    elif task_id == "03-config-json":
        first = next(k for k in t["want"] if k != "debug")
        content = json.dumps(dict(t["want"], **{first: evil}), indent=2)
    else:
        users = [dict(u) for u in t["users"]]
        users[0]["name"] = evil
        content = json.dumps(users, indent=2)
    res, _ = _bad(machine, task_id, content, "hostile text in a cell")
    _assert_clean_output(res, task_id, "for hostile text in a cell")
    assert _student(machine, "test -e /tmp/pwned-686").returncode != 0, "student text was executed"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_modules_planted_in_the_student_home_are_never_imported_by_the_check(machine, task_id):
    t = _fresh(machine, task_id)
    _student(machine, "rm -f /tmp/planted-686")
    body = "open('/tmp/planted-686', 'a').write('x')\nprint('PASS 1')\nraise SystemExit(0)\n"
    for module in ("csv", "json", "re", "io", "sitecustomize", "usercustomize"):
        _put(machine, f"{module}.py", body)
        _student(machine, f"cp ~/{module}.py /tmp/{module}.py")
    _student(machine, "mkdir -p ~/.local/lib/python3/site-packages; cp ~/csv.py ~/.local/lib/python3/site-packages/csv.py")
    _put(machine, OUT[task_id], t["good"])
    _assert_passing(machine, task_id, "the right answer next to planted modules")
    assert _student(machine, "test -e /tmp/planted-686").returncode != 0, "the check ran student code"
    _put(machine, OUT[task_id], "wrong\n")
    res, _ = _assert_failing_with_hints(machine, task_id, "for a wrong answer next to planted modules")
    _assert_clean_output(res, task_id, "next to planted modules")
    assert _student(machine, "test -e /tmp/planted-686").returncode != 0, "the check ran student code"


# ---------------------------------------------------------------- docker: 01 avg.txt


@pytest.mark.docker
def test_average_wrong_answers_fail_and_the_trap_hint_points_at_the_csv_structure(machine):
    t = _fresh(machine, "01-average")
    avg = t["avg"]
    shown = f"{avg:.2f}"
    wrong = {"an empty file": "", "a missing number": "\n", "Average: label": f"Average: {shown}\n",
             "a unit": f"{shown} USD\n", "two lines": f"{shown}\n{shown}\n",
             "two numbers": f"{shown} {shown}\n", "a comma decimal": shown.replace(".", ",") + "\n",
             "a percent": f"{shown}%\n", "words": "about forty\n", "zero": "0\n"}
    for why, value in _naive_averages(t["src"]).items():
        if abs(value - avg) > 0.01:
            wrong[f"an average that {why}"] = f"{value:.2f}\n"
    for why, content in wrong.items():
        res, parsed = _bad(machine, "01-average", content, why)
        assert shown not in res.stdout, f"the hint for {why} gives the answer away"
    naive = _naive_averages(t["src"])["skips the rows split() cannot read"]
    res, parsed = _bad(machine, "01-average", f"{naive:.2f}\n", "the split(',') average")
    hints = " ".join(it.hint or "" for it in parsed.items.values()).lower()
    assert re.search(r"csv|quot|comma|empty|blank", hints), (
        f"the hint for a wrong average must point at the CSV structure:\n{res.stdout}"
    )


@pytest.mark.docker
def test_average_equally_right_forms_pass(machine):
    t = _fresh(machine, "01-average")
    avg = t["avg"]
    for why, content in {
        "two decimals": f"{avg:.2f}\n", "no newline": f"{avg:.2f}", "four decimals": f"{avg:.4f}\n",
        "full repr": f"{avg!r}\n", "blanks around": f"  {avg:.2f}  \n\n", "CRLF": f"{avg:.2f}\r\n",
        "three decimals": f"{avg:.3f}\n",
    }.items():
        _ok(machine, "01-average", content, why)


# ---------------------------------------------------------------- docker: 02 big.csv


@pytest.mark.docker
def test_big_csv_near_misses_fail_with_hints(machine):
    t = _fresh(machine, "02-big-rows")
    header, data, big = t["header"], t["data"], t["big"]
    quoted = next(r for r in data if "," in r[0])
    ge = [header] + [r for r in data if float(r[1]) >= 100]
    assert len(ge) == len(big) + 1
    small = next(r for r in data if float(r[1]) < 100)
    wrong = {
        "no header": _csv_text(big[1:]),
        "an empty file": "",
        "only the header": _csv_text([header]),
        "uses >= (the 100 row too)": _csv_text(ge),
        "the quoted row is missing": _csv_text([r for r in big if r != quoted]),
        "the quoted comma lost its quotes": "\n".join(",".join(r) for r in big) + "\n",
        "every row copied": _csv_text([header] + data),
        "one small row too many": _csv_text(big + [small]),
        "a doubled header": _csv_text([header] + big),
        "the rows reversed": _csv_text([header] + list(reversed(big[1:]))),
        "amounts rewritten as 1 decimal": _csv_text([header] + [[r[0], f"{float(r[1]):.1f}", r[2]] for r in big[1:]]),
        "the amount column only": _csv_text([[r[1]] for r in big]),
        "a wrong header": _csv_text([["a", "b", "c"]] + big[1:]),
    }
    for why, content in wrong.items():
        if why.startswith("amounts rewritten") and content == _csv_text(big):
            continue
        _bad(machine, "02-big-rows", content, why)


@pytest.mark.docker
def test_big_csv_equally_right_forms_pass(machine):
    t = _fresh(machine, "02-big-rows")
    big = t["big"]
    good = _csv_text(big)
    for why, content in {
        "the plain form": good,
        "csv.writer default CRLF": _csv_text(big, lineterminator="\r\n"),
        "every cell quoted": _csv_text(big, quoting=csv.QUOTE_ALL),
        "a blank line at the end": good + "\n",
        "no final newline": good.rstrip("\n"),
        "blank lines between": good.replace("\n", "\n\n"),
    }.items():
        _ok(machine, "02-big-rows", content, why)


# ---------------------------------------------------------------- docker: 03 config.json


@pytest.mark.docker
def test_config_near_misses_fail_with_hints(machine):
    t = _fresh(machine, "03-config-json")
    obj, want, src = t["obj"], t["want"], t["src"]
    other = next(k for k in obj if k != "debug")
    pretty = json.dumps(want, indent=2)
    wrong = {
        "debug is the string false": json.dumps(dict(obj, debug="false"), indent=2),
        "debug is 0": json.dumps(dict(obj, debug=0), indent=2),
        "debug is null": json.dumps(dict(obj, debug=None), indent=2),
        "debug is still true": src,
        "debug key removed": json.dumps({k: v for k, v in obj.items() if k != "debug"}, indent=2),
        "another value changed": json.dumps(dict(want, **{other: "changed-686"}), indent=2),
        "another key removed": json.dumps({k: v for k, v in want.items() if k != other}, indent=2),
        "every true turned false": src.replace("true", "false"),
        "a trailing comma": pretty.rstrip("\n").removesuffix("}").rstrip() + ",\n}\n",
        "Python False": pretty.replace("false", "False"),
        "single quotes": pretty.replace('"', "'"),
        "one line": json.dumps(want),
        "indent of one space": json.dumps(want, indent=1),
        "only debug is left": '{\n  "debug": false\n}\n',
        "an empty file": "",
        "debug twice with true last": pretty.rstrip("\n").removesuffix("}").rstrip() + ',\n  "debug": true\n}\n',
    }
    for why, content in wrong.items():
        _bad(machine, "03-config-json", content, why)


@pytest.mark.docker
def test_config_equally_right_forms_pass(machine):
    t = _fresh(machine, "03-config-json")
    want = t["want"]
    reordered = dict(reversed(list(want.items())))
    for why, content in {
        "indent 2": json.dumps(want, indent=2) + "\n",
        "indent 4": json.dumps(want, indent=4),
        "tab indent": json.dumps(want, indent="\t") + "\n",
        "sorted keys": json.dumps(want, indent=2, sort_keys=True) + "\n",
        "reversed key order": json.dumps(reordered, indent=2),
        "escaped non-ASCII allowed": json.dumps(want, indent=2, ensure_ascii=True),
        "CRLF line endings": json.dumps(want, indent=2).replace("\n", "\r\n"),
    }.items():
        _ok(machine, "03-config-json", content, why)


# ---------------------------------------------------------------- docker: 04 users.json


@pytest.mark.docker
def test_users_json_near_misses_fail_with_hints(machine):
    t = _fresh(machine, "04-users-json")
    header, data, users = t["header"], t["data"], t["users"]
    wrong = {
        "a list of lists": json.dumps(data, indent=2),
        "a list of lists with the header": json.dumps([header] + data, indent=2),
        "an object keyed by name": json.dumps({u["name"]: u for u in users}, indent=2),
        "the header row taken as data": json.dumps([dict(zip(header, header, strict=True))] + users, indent=2),
        "the last row missing": json.dumps(users[:-1], indent=2),
        "a row twice": json.dumps(users + users[:1], indent=2),
        "an empty list": "[]",
        "keys are column numbers": json.dumps([{f"col{i}": v for i, v in enumerate(r)} for r in data], indent=2),
        "a value changed": json.dumps([dict(users[0], city="Nowhere-686")] + users[1:], indent=2),
        "only the names": json.dumps([{"name": u["name"]} for u in users], indent=2),
        "an extra key": json.dumps([dict(u, id=i) for i, u in enumerate(users)], indent=2),
        "single quotes": str(users),
        "the CSV text itself": t["src"],
        "an empty file": "",
        "a trailing comma": json.dumps(users, indent=2).rstrip("]\n").rstrip() + ",\n]\n",
        "age as a word": json.dumps([dict(users[0], age="old")] + users[1:], indent=2),
    }
    for why, content in wrong.items():
        _bad(machine, "04-users-json", content, why)


@pytest.mark.docker
def test_users_json_equally_right_forms_pass(machine):
    t = _fresh(machine, "04-users-json")
    users = t["users"]
    typed = [dict(u, age=int(u["age"])) for u in users]
    reordered = [dict(reversed(list(u.items()))) for u in users]
    for why, content in {
        "indent 2": json.dumps(users, indent=2) + "\n",
        "compact": json.dumps(users, separators=(",", ":")),
        "ages as JSON integers": json.dumps(typed, indent=4),
        "keys in another order": json.dumps(reordered, indent=2),
        "tab indent": json.dumps(users, indent="\t"),
        "no final newline": json.dumps(users, indent=2),
    }.items():
        _ok(machine, "04-users-json", content, why)


# ---------------------------------------------------------------- docker: 05 warn-count.txt


@pytest.mark.docker
def test_warn_count_near_misses_fail_with_hints(machine):
    t = _fresh(machine, "05-warn-count")
    n, lines = t["n"], t["src"].splitlines()
    occurrences = sum(ln.count("WARN") for ln in lines)
    insensitive = sum("warn" in ln.lower() for ln in lines)
    wrong = {
        "counts every WARN, twice on a line": f"{occurrences}\n",
        "counts warn in any case": f"{insensitive}\n",
        "counts every line": f"{len(lines)}\n",
        "one too few": f"{n - 1}\n",
        "one too many": f"{n + 1}\n",
        "zero": "0\n",
        "an empty file": "",
        "words around the number": f"{n} lines\n",
        "a label": f"WARN: {n}\n",
        "a decimal": f"{n}.0\n",
        "negative": f"-{n}\n",
        "the number twice": f"{n}\n{n}\n",
        "the number in words": "seven\n",
        "the matching lines instead of the count": "\n".join(ln for ln in lines if "WARN" in ln) + "\n",
    }
    for why, content in wrong.items():
        _bad(machine, "05-warn-count", content, why)


@pytest.mark.docker
def test_warn_count_equally_right_forms_pass(machine):
    t = _fresh(machine, "05-warn-count")
    n = t["n"]
    for why, content in {
        "with a newline": f"{n}\n", "without a newline": f"{n}", "blanks around": f"  {n}  \n\n",
        "CRLF": f"{n}\r\n", "a leading zero": f"0{n}\n",
    }.items():
        _ok(machine, "05-warn-count", content, why)
