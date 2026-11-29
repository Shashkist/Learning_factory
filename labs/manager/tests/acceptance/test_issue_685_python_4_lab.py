"""Acceptance tests for issue #685: lab content "Python 4: errors, modules and virtual environments" (en + he), lesson 18 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/python/python-4/lab.yaml   course dir `python`, lab id `python-4`. module: 2,
    lesson: 18 (D191 v2 numbering), image: term, sudo: false (explicit key), status: published
    (D191), no internet, time_limit_min 45. The student has no sudo.

Tasks (ids and order are fixed; kind in brackets; the files the student writes in brackets)
    01-safe-div            [hands-on]  ~/safe_div.py A B     A and B are whole numbers (may be negative
                                       or 0). Prints A / B as Python prints a true division (`10 2`
                                       prints `5.0`, `7 2` prints `3.5`), or exactly
                                       `cannot divide by zero` when B is 0, without a traceback.
                                       Exit code 0 in both cases and nothing on stderr.
    02-missing-config      [hands-on]  ~/read_config.py FILE prints the first line of FILE (without its
                                       newline), or exactly `missing config` when FILE does not
                                       exist (no traceback, exit 0, nothing on stderr). `setup.sh`
                                       writes ~/app.conf (a few fake `key=value` lines); the task text
                                       shows `python3 read_config.py app.conf` and a call with a name
                                       that does not exist (for example `missing.conf`).
    03-helpers-main        [hands-on]  ~/helpers.py defines `greet(name)` which RETURNS `Hello, NAME!`
                                       (`Hello, ` + name + `!`); ~/main.py NAME imports greet from
                                       helpers and prints exactly what greet returns
                                       (`python3 main.py Dana` prints `Hello, Dana!`), nothing else on
                                       stdout and nothing on stderr.
    04-venv                [hands-on]  `setup.sh` creates the folder ~/proj (owned by student) and
                                       ~/proj/report.py. report.py, when run, writes ~/proj/report.txt
                                       (next to itself, the path comes from the script's own
                                       location) with facts about the interpreter that ran it and a
                                       proof line that depends on a token that setup.sh picks at random
                                       on every run (setup embeds it in report.py). The student creates
                                       ~/proj/.venv with `python3 -m venv` and runs report.py with the
                                       venv's python (`cd ~/proj && .venv/bin/python report.py`). The
                                       task text shows `python3 -m venv`, `~/proj/.venv` and `report.py`
                                       in code spans.
    05-negative-age        [hands-on]  ~/age.py defines `check_age(age)` for whole numbers: it raises
                                       `ValueError("age cannot be negative")` when age < 0 (a subclass
                                       of ValueError is fine, the message must be exactly that) and
                                       otherwise returns age unchanged (0 is a valid age). The task
                                       text shows `check_age(-1)` and `check_age(30)` style calls.
    06-except-quiz         [quiz]      `except Exception:` versus a bare `except:`. The question shows
                                       both in code spans; the correct option says that a bare
                                       `except:` also catches KeyboardInterrupt and SystemExit while
                                       `except Exception:` does not. It is the only option that names
                                       both `KeyboardInterrupt` and `SystemExit`; one distractor says
                                       they are identical, one swaps them (names KeyboardInterrupt for
                                       `except Exception:` only). The correct index is not 0.
    07-broad-except-trap   [hands-on]  ~/stats.py, the deliberate trap (D191). `setup.sh` writes a
                                       starter ~/stats.py whose `average(values)` has a typo in a name
                                       (`totl` for `total`) hidden by a broad `except Exception:` that
                                       returns the text `no numbers`. So the starter prints `no numbers`
                                       for `python3 stats.py 2 4 6` too, exit 0, no traceback.
                                       Contract of the fixed file: `average(values)` takes a list of
                                       numbers and returns their mean as a float, or the string
                                       `no numbers` for an empty list, and it must NOT swallow other
                                       errors (`average(["a", "b"])` must raise). As a script,
                                       `python3 stats.py 2 4 6` prints `4.0` and `python3 stats.py`
                                       (no arguments) prints `no numbers`; the script turns its
                                       arguments into floats. The task text does not say `typo`,
                                       `NameError`, `except`, `swallow` or `broad`; solution.en.md
                                       explains the typo, `NameError`, `except Exception` and
                                       `ZeroDivisionError`. The hint of the failing item that catches a
                                       swallowing `except` names the `except` (or says swallow/catch).

Script contract (01, 02, 03, 07)
    Run as `python3 <name>.py <args>` (no x bit, no shebang needed), print the answer on stdout,
    exit 0, print nothing on stderr (a traceback, real or only written to stderr, is a FAIL), read no
    stdin. Output is compared with trailing whitespace trimmed. Module files (helpers.py, age.py,
    stats.py) may print at import time (that is harmless) but never to the protocol.

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md, setup.sh, check.sh, and the exam-only `solution.sh` (commands that solve the
    task, run as `student` through a login shell; it writes the files into the home folder with
    heredocs; for 04 it runs `python3 -m venv` and the venv's python). The validator and loader ignore
    it (never exposed). Every .sh: LF endings, `#!/bin/sh` or `#!/bin/bash` (or `/usr/bin/env`)
    shebang, tracked in git with mode 100755 (checked with `git ls-files -s`).

check.sh protocol (spec section 7, asserted exactly): runs as root (no capabilities beyond
    SETUID/SETGID), finishes in under 20 s however the student's code behaves (a hanging script costs
    one shared budget, not 20 s per run), prints `PASS <n>` or `FAIL <n> <hint>` per checklist item
    (N >= 2), exactly one such line per item, exit 0 only when all pass, every FAIL line carries a
    non-empty hint. The student's code is run as `student` (su/setpriv/runuser), under `timeout`,
    with stdin closed, stdout and stderr both capped inside the producing process (the file contains
    `head -c`; nothing a student prints may fill /tmp), in a scratch folder that the check removes
    (the student's home is never changed: no __pycache__, no stray files, whatever the code does).
    Student text in a hint goes through `printf '%s'`. setup.sh: run as root, exit 0, self-contained,
    idempotent, and replaces the state its task is about (after the solution a second run brings the
    task back to failing).

Hidden inputs (D191): the check runs the student's code on inputs that are in no task text, so a
    hard-coded answer or a lookup table of the examples fails; equally correct implementations pass.
    03 proves the import by behaviour (a copy of main.py next to a replaced helpers.py prints what
    the replaced greet returns). 04 proves a real venv (pyvenv.cfg, bin/activate, a site-packages
    folder, bin/python runs and has the venv as its sys.prefix) and a real run (the report.txt that
    this setup's report.py wrote under the venv's interpreter; a changed report.py, a report from an
    earlier setup, a report made with another interpreter or an edited copy of one does not count).

Quiz 06: `question` and `options` in en and he (Latin technical terms inside Hebrew text), `correct`
    an int index.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags (the #12
exam's `machine` fixture). Students are fake; no real student data in fixtures.
"""
# ruff: noqa: F811, E501
import base64
import json
import re
import shlex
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
LAB_DIR = CONTENT_ROOT / "python" / "python-4"
LAB_ID = "python-4"
LAB_KEY = "python/python-4"

TASKS = [
    ("01-safe-div", "hands-on"),
    ("02-missing-config", "hands-on"),
    ("03-helpers-main", "hands-on"),
    ("04-venv", "hands-on"),
    ("05-negative-age", "hands-on"),
    ("06-except-quiz", "quiz"),
    ("07-broad-except-trap", "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
# the file whose content the student writes (the one the hostile cases change)
PRIMARY = {
    "01-safe-div": "safe_div.py",
    "02-missing-config": "read_config.py",
    "03-helpers-main": "main.py",
    "05-negative-age": "age.py",
    "07-broad-except-trap": "stats.py",
}
PY_TASKS = sorted(PRIMARY)
# tasks whose file is run as a script by the check (output compared); 05 is only imported
SCRIPT_TASKS = ["01-safe-div", "02-missing-config", "03-helpers-main", "07-broad-except-trap"]
SOLUTION_MENTIONS = {
    "01-safe-div": ["safe_div.py"],
    "02-missing-config": ["read_config.py"],
    "03-helpers-main": ["helpers.py", "main.py"],
    "04-venv": ["-m venv", "report.py"],
    "05-negative-age": ["age.py"],
    "07-broad-except-trap": ["stats.py"],
}
TEXT_PINS = {
    "01-safe-div": ["safe_div.py", "cannot divide by zero"],
    "02-missing-config": ["read_config.py", "app.conf", "missing config"],
    "03-helpers-main": ["helpers.py", "main.py", "greet", "Hello, "],
    "04-venv": ["python3 -m venv", "~/proj/.venv", "report.py"],
    "05-negative-age": ["age.py", "check_age", "ValueError", "age cannot be negative"],
    "07-broad-except-trap": ["stats.py", "average", "no numbers"],
}
HEBREW = re.compile("[\u0590-\u05ff]")
EX = "/tmp/ex685"
GONE = "cannot divide by zero"


# ---------------------------------------------------------------- reference behaviour (host side)


def ref_div(a: str, b: str) -> str:
    return GONE if int(b) == 0 else str(int(a) / int(b))


def ref_avg(args: list[str]) -> str:
    if not args:
        return "no numbers"
    vals = [float(a) for a in args]
    return str(sum(vals) / len(vals))


# hidden inputs: in no task text
DIV_CASES = [
    ("7", "2"), ("-9", "3"), ("0", "5"), ("1", "8"), ("0", "0"), ("-4", "0"), ("100", "25"),
    ("1", "3"), ("5", "-2"), ("123456", "0"),
]
CONFIG_FILES = [
    ("mode=demo\nlevel=3\n", "mode=demo"),
    ("alpha\n", "alpha"),
    ("x=1", "x=1"),
    ("# comment\nkey=value\n", "# comment"),
    ("first line here\nsecond\nthird\n", "first line here"),
]
CONFIG_MISSING = [f"{EX}/nope.conf", "nothere.conf", f"{EX}/no-dir/none.conf"]
GREET_NAMES = ["Noa", "Ron", "Dana Levi", "x", "Omer-Tal"]
AVG_ARGS = [
    ["3", "9", "12"], ["1", "2"], ["10"], ["-3", "3"], ["1", "2", "4"], ["5", "5", "5", "5"],
    [], ["0.5", "1.5"],
]
AGE_DRIVER = (
    "import json, age\n"
    "out = []\n"
    "for v in (-1, -7, -100, -2147483648):\n"
    "    try:\n"
    "        age.check_age(v)\n"
    "        out.append(['returned', v])\n"
    "    except ValueError as e:\n"
    "        out.append(['ValueError', str(e)])\n"
    "    except BaseException as e:\n"
    "        out.append([type(e).__name__, str(e)])\n"
    "for v in (0, 1, 17, 30, 120):\n"
    "    out.append(['returned', age.check_age(v)])\n"
    "print(json.dumps(out))\n"
)
AGE_WANT = [["ValueError", "age cannot be negative"]] * 4 + [["returned", v] for v in (0, 1, 17, 30, 120)]
STATS_DRIVER = (
    "import json, stats\n"
    "out = [stats.average([2, 4, 6]), stats.average([1, 2]), stats.average([10]),\n"
    "       stats.average([-3, 3]), stats.average([])]\n"
    "for bad in (['a', 'b'], [1, 'x'], ['7']):\n"
    "    try:\n"
    "        stats.average(bad)\n"
    "        out.append('swallowed')\n"
    "    except Exception:\n"
    "        out.append('raised')\n"
    "print(json.dumps(out))\n"
)
STATS_WANT = [4.0, 1.5, 10.0, 0.0, "no numbers", "raised", "raised", "raised"]
PROBE_HELPERS = "def greet(name):\n    return '<<' + name + '>>'\n"

# the plain correct file(s) of every task: the base that the hostile cases change
STATS_TMPL = (
    "import sys\n\n\ndef average(values):\n    try:\n        total = sum(values)\n"
    "        return total / len(values)\n    except{exc}:\n        return 'no numbers'\n\n\n"
    "if __name__ == '__main__':\n    print(average([float(a) for a in sys.argv[1:]]))"
)
REF = {
    "01-safe-div": {
        "safe_div.py": (
            "import sys\n\ntry:\n    print(int(sys.argv[1]) / int(sys.argv[2]))\n"
            "except ZeroDivisionError:\n    print('cannot divide by zero')"
        ),
    },
    "02-missing-config": {
        "read_config.py": (
            "import sys\n\ntry:\n    with open(sys.argv[1]) as f:\n        print(f.readline().rstrip('\\n'))\n"
            "except FileNotFoundError:\n    print('missing config')"
        ),
    },
    "03-helpers-main": {
        "helpers.py": "def greet(name):\n    return 'Hello, ' + name + '!'",
        "main.py": "import sys\nfrom helpers import greet\n\nprint(greet(sys.argv[1]))",
    },
    "05-negative-age": {
        "age.py": "def check_age(age):\n    if age < 0:\n        raise ValueError('age cannot be negative')\n    return age",
    },
    "07-broad-except-trap": {"stats.py": STATS_TMPL.format(exc=" ZeroDivisionError")},
}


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


def _examples(task_id: str, script: str) -> list[list[str]]:
    """The `python3 <script> <args>` examples that the English task text shows."""
    out = []
    for span in _code_spans(_text(_task_dir(task_id) / "task.en.md")):
        for line in span.splitlines():
            m = re.search(rf"python3\s+(?:~/)?{re.escape(script)}(?:\s+(.+))?$", line.strip())
            if m:
                out.append(shlex.split(m.group(1) or "", comments=True))
    return out


# ---------------------------------------------------------------- non-docker: validator and shape


def test_validator_accepts_the_lab_with_no_errors():
    res = _load()
    assert LAB_KEY not in res.errors, res.errors.get(LAB_KEY)
    assert LAB_ID in res.labs, f"{LAB_ID} not loaded; all errors: {res.errors}"


def test_lab_is_module_2_lesson_18_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (2, 18)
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


def test_quiz_correct_answer_is_not_the_first_option():
    """Not every quiz answer sits at index 0 (the validator also refuses a lab of only `correct: 0`)."""
    assert _task("06-except-quiz").correct != 0
    assert _raw_task("06-except-quiz")["correct"] != 0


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


@pytest.mark.parametrize(
    ("task_id", "script"),
    [
        ("01-safe-div", "safe_div.py"),
        ("02-missing-config", "read_config.py"),
        ("03-helpers-main", "main.py"),
        ("07-broad-except-trap", "stats.py"),
    ],
)
def test_task_text_shows_a_command_example(task_id, script):
    assert _examples(task_id, script), f"{task_id}/task.en.md shows no `python3 {script} ...` example"
    assert any(
        f"python3 {script}" in s for s in _code_spans(_text(_task_dir(task_id) / "task.he.md"))
    ), f"{task_id}/task.he.md shows no `python3 {script} ...` example"


def test_age_task_text_shows_a_negative_and_a_normal_call_in_both_languages():
    d = _task_dir("05-negative-age")
    for name in ("task.en.md", "task.he.md"):
        spans = "\n".join(_code_spans(_text(d / name)))
        assert re.search(r"check_age\(-\d+\)", spans), f"{name} shows no negative call"
        assert re.search(r"check_age\(\d+\)", spans), f"{name} shows no normal call"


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
    """Tracked files carry mode 100755 in the index (a file made on Windows is 100644 by default)."""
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


def test_solution_sh_names_the_files_and_uses_no_sudo():
    for task_id, names in SOLUTION_MENTIONS.items():
        code = _text(_task_dir(task_id) / "solution.sh")
        for name in names:
            assert name in code, f"{task_id}/solution.sh never mentions {name}"
        assert "sudo" not in code


def test_the_trap_is_not_given_away_in_the_task_text_but_explained_in_the_solution():
    d = _task_dir("07-broad-except-trap")
    for lang in ("en", "he"):
        task_text = _text(d / f"task.{lang}.md").lower()
        for word in ("typo", "nameerror", "except", "swallow", "broad"):
            assert word not in task_text, f"task 07 ({lang}) must not give away the trap ({word!r})"
    solution = _text(d / "solution.en.md")
    for needed in ("NameError", "except Exception", "ZeroDivisionError"):
        assert needed in solution, f"solution 07 must mention {needed}"
    assert "typo" in solution.lower(), "solution 07 must name the typo"
    assert "totl" in solution, "solution 07 must show the misspelled name `totl`"


def test_the_venv_task_does_not_hand_over_the_proof():
    """The check works on a token and a hash that the task text must not explain away."""
    d = _task_dir("04-venv")
    for lang in ("en", "he"):
        text = _text(d / f"task.{lang}.md").lower()
        for word in ("token", "sha256", "hash"):
            assert word not in text, f"task 04 ({lang}) explains the proof ({word!r})"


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
def test_check_scripts_run_code_as_student_bounded_and_capped_inside_the_pipe(task_id):
    code = _text(_task_dir(task_id) / "check.sh")
    assert "python" in code, f"check.sh of {task_id} never runs python"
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


def test_except_quiz_is_about_bare_except_and_one_option_is_right():
    task = _task("06-except-quiz")
    q = task.question["en"]
    assert "except Exception" in q and re.search(r"except\s*:", q), (
        "the question must show `except Exception:` and a bare `except:`"
    )
    right = [
        i for i, o in enumerate(task.options)
        if re.search(r"\bKeyboardInterrupt\b", o["en"]) and re.search(r"\bSystemExit\b", o["en"])
    ]
    assert right == [task.correct], f"only the correct option names KeyboardInterrupt and SystemExit; got {right}"
    he = task.options[task.correct]["he"]
    assert "KeyboardInterrupt" in he and "SystemExit" in he, "he keeps both names in English"
    wrong = [o["en"] for i, o in enumerate(task.options) if i != task.correct]
    assert any(re.search(r"identical|same", o, re.I) for o in wrong), "a distractor says they are identical"
    assert any(
        re.search(r"\bKeyboardInterrupt\b", o) and not re.search(r"\bSystemExit\b", o) for o in wrong
    ), "a distractor swaps the two (names KeyboardInterrupt only)"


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
    sol = _student(machine, _text(_task_dir(task_id) / "solution.sh"), timeout=120)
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
    return " ".join(it.hint or "" for it in parsed.items.values() if not it.passed).lower()


def _files_code(files: dict) -> str:
    parts = []
    for name, body in files.items():
        if body is None:
            parts.append(f"rm -f ~/{name}\n")
        else:
            assert "EOS_685" not in body
            parts.append(f"cat > ~/{name} <<'EOS_685'\n{body}\nEOS_685\n")
    return "".join(parts)


def _write(machine: str, task_id: str, override):
    """Put the plain correct files of the task in the home folder, with `override` changed.

    `override` is a body for the task's primary file, or a dict of file name to body (None removes)."""
    files = dict(REF[task_id])
    if isinstance(override, str):
        files[PRIMARY[task_id]] = override
    else:
        files.update(override)
    r = _student(machine, _files_code(files))
    assert r.returncode == 0, r.stderr


def _near_miss(machine, task_id, override, why):
    """Fresh state of the task, then plausible wrong files: the check must refuse them."""
    _setup(machine, task_id)
    _write(machine, task_id, override)
    return _assert_failing_with_hints(machine, task_id, f"for {why}")


def _alternative(machine, task_id, override, why):
    _setup(machine, task_id)
    _write(machine, task_id, override)
    _assert_passing(machine, task_id, why)


def _put(machine: str, path: str, content: str):
    b64 = base64.b64encode(content.encode()).decode()
    r = _student(machine, f"mkdir -p {EX} && mkdir -p $(dirname {path}) && echo {b64} | base64 -d > {path}")
    assert r.returncode == 0, r.stderr


def _prepend(machine: str, name: str, code: str):
    """Put code in front of the student's solved file."""
    assert "EOS_685" not in code
    r = _student(
        machine,
        f"cd ~ && {{ cat <<'EOS_685'\n{code}\nEOS_685\ncat {name}; }} > {name}.new && mv {name}.new {name}\n",
    )
    assert r.returncode == 0, r.stderr


def _run(machine: str, command: str):
    """Run a command line as student in its home; returns (stdout without trailing blanks, exit code)."""
    res = _student(machine, f"cd ~ && {command}")
    return res.stdout.rstrip(), res.returncode


def _alive(machine: str):
    res = _docker("inspect", "-f", "{{.State.OOMKilled}} {{.State.Running}}", machine)
    assert res.stdout.strip() == "false true", f"the lab container died or hit the memory limit: {res.stdout}"
    used = int(_docker("exec", machine, "sh", "-c", "du -sk /tmp | cut -f1").stdout.split()[0])
    assert used < 4096, f"the check left {used} KB in /tmp (student output must be capped inside the pipe)"


def _listing(machine: str) -> str:
    return _student(
        machine, "cd ~ && find . -xdev | sort | xargs -d '\\n' sha256sum 2>/dev/null; ls -la --time-style=+ ~"
    ).stdout


def _solved(machine: str, task_id: str):
    _setup(machine, task_id)
    _solve(machine, task_id)


def _module_json(machine: str, name: str, driver: str):
    _put(machine, f"{EX}/{name}.py", driver)
    res = _student(machine, f'cd ~ && python3 -c "$(cat {EX}/{name}.py)"')
    assert res.returncode == 0, f"the driver failed: {res.stdout}\n{res.stderr}"
    return json.loads([ln for ln in res.stdout.splitlines() if ln.strip()][-1])


def _cases(machine: str, task_id: str) -> list[tuple[str, str]]:
    """(command, expected stdout) for a script task, on inputs that are in no task text."""
    cases: list[tuple[str, str]] = []
    if task_id == "01-safe-div":
        cases = [(f"python3 safe_div.py {a} {b}", ref_div(a, b)) for a, b in DIV_CASES]
    elif task_id == "02-missing-config":
        for i, (text, want) in enumerate(CONFIG_FILES):
            _put(machine, f"{EX}/c{i}.conf", text)
            cases.append((f"python3 read_config.py {EX}/c{i}.conf", want))
        cases += [(f"python3 read_config.py {shlex.quote(p)}", "missing config") for p in CONFIG_MISSING]
    elif task_id == "03-helpers-main":
        cases = [(f"python3 main.py {shlex.quote(n)}", f"Hello, {n}!") for n in GREET_NAMES]
    elif task_id == "07-broad-except-trap":
        cases = [(f"python3 stats.py {shlex.join(a)}", ref_avg(a)) for a in AVG_ARGS]
    return cases


def _expect(machine: str, task_id: str):
    for cmd, want in _cases(machine, task_id):
        res = _student(machine, f"cd ~ && {cmd}")
        assert (res.stdout.rstrip(), res.returncode) == (want, 0), (cmd, want, res.stdout, res.stderr)
        assert "Traceback" not in res.stderr and res.stderr.strip() == "", (cmd, res.stderr)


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


RESTORED = {
    "01-safe-div": "test ! -e ~/safe_div.py",
    "02-missing-config": "test ! -e ~/read_config.py && test -s ~/app.conf",
    "03-helpers-main": "test ! -e ~/helpers.py && test ! -e ~/main.py",
    "04-venv": "test ! -e ~/proj/.venv && test ! -e ~/proj/report.txt && test -s ~/proj/report.py",
    "05-negative-age": "test ! -e ~/age.py",
    "07-broad-except-trap": 'test "$(python3 ~/stats.py 2 4 6)" = "no numbers"',
}


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_run_again_after_the_solution_restores_the_starting_state(machine, task_id):
    _solved(machine, task_id)
    _setup(machine, task_id)  # Restart task / Next: setup on the student's current machine
    _assert_failing_with_hints(machine, task_id, "after setup re-ran over a solved task")
    _, rc = _run(machine, RESTORED[task_id])
    assert rc == 0, f"setup of {task_id} did not restore the starting state ({RESTORED[task_id]})"


@pytest.mark.docker
def test_setup_of_one_task_does_not_remove_the_work_of_another(machine):
    for task_id in HANDS_ON_IDS:
        _setup(machine, task_id)
        _solve(machine, task_id)
    for task_id in HANDS_ON_IDS:
        _assert_passing(machine, task_id, "the solution after the other tasks' setups ran")


@pytest.mark.docker
def test_setup_writes_the_config_and_the_project_folder(machine):
    _setup(machine, "02-missing-config")
    r = _student(machine, "head -n 1 ~/app.conf")
    assert r.returncode == 0 and r.stdout.strip(), "setup must leave a readable ~/app.conf"
    _setup(machine, "04-venv")
    out, rc = _run(machine, "stat -c %U ~/proj && test -r ~/proj/report.py && test -w ~/proj")
    assert rc == 0 and out.split()[0] == "student", "~/proj must be the student's folder with a readable report.py"


@pytest.mark.docker
def test_the_starter_of_the_trap_task_really_hides_the_typo(machine):
    """The trap is real: the broken starter prints `no numbers` for good input, with no traceback."""
    _setup(machine, "07-broad-except-trap")
    for args in ("2 4 6", "10", ""):
        res = _student(machine, f"cd ~ && python3 stats.py {args}")
        assert (res.stdout.strip(), res.returncode) == ("no numbers", 0), (args, res.stdout, res.stderr)
        assert "Traceback" not in res.stderr
    src = _student(machine, "cat ~/stats.py").stdout
    assert "except Exception" in src and "totl" in src, "the starter has the broad except and the typo"


# ---------------------------------------------------------------- docker: python files, generic hostile probes


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_a_python_file_needs_no_executable_bit(machine, task_id):
    _solved(machine, task_id)
    r = _student(machine, "cd ~ && chmod 644 *.py")
    assert r.returncode == 0
    _assert_passing(machine, task_id, "the solution without an x bit")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_a_missing_file_and_a_broken_file_fail_with_hints(machine, task_id):
    name = PRIMARY[task_id]
    _setup(machine, task_id)
    _student(machine, f"rm -f ~/{name}")
    _assert_failing_with_hints(machine, task_id, "with no file")
    for why, body in {
        "a syntax error": "print('oops'",
        "a traceback": "raise SystemExit(3)",
        "an empty file": "",
    }.items():
        _write(machine, task_id, body)
        _assert_failing_with_hints(machine, task_id, f"for {why}")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_the_check_runs_the_code_and_never_as_root(machine, task_id):
    _solved(machine, task_id)
    probe = 'import os; open("/tmp/who-ran-685", "a").write(str(os.getuid()) + chr(10))'
    r = _student(machine, f"rm -f /tmp/who-ran-685; sed -i '1i {probe}' ~/{PRIMARY[task_id]}")
    assert r.returncode == 0
    _assert_passing(machine, task_id, "the solution with an id probe")
    who = _student(machine, "cat /tmp/who-ran-685").stdout.split()
    assert who, f"the check of {task_id} never ran ~/{PRIMARY[task_id]}"
    assert "0" not in who, f"the check of {task_id} ran the student's code as root: {who}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_code_that_sleeps_forever_does_not_hang_the_check(machine, task_id):
    _solved(machine, task_id)
    _prepend(machine, PRIMARY[task_id], "import time\ntime.sleep(600)")
    _assert_failing_with_hints(machine, task_id, "for code that sleeps 600 s")  # < 20 s inside
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_code_that_prints_forever_does_not_hang_or_flood_the_check(machine, task_id):
    """The output is capped inside the producing process, before `$(...)` could collect it."""
    _solved(machine, task_id)
    _prepend(machine, PRIMARY[task_id], "while True:\n    print('x' * 80)")
    res, _ = _assert_failing_with_hints(machine, task_id, "for code that prints without end")
    assert "xxxxxxxxxx" not in res.stdout, "the student's endless text leaked into the check output"
    assert len(res.stdout) < 20000
    _alive(machine)
    _solved(machine, task_id)
    _student(machine, f"printf '%s\\n' \"while True: print('x' * 1000)\" >> ~/{PRIMARY[task_id]}")
    res, _ = _assert_failing_with_hints(machine, task_id, "for code that prints endlessly after the answer")
    assert len(res.stdout) < 20000
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_code_that_floods_stderr_does_not_hang_or_flood_the_check(machine, task_id):
    _solved(machine, task_id)
    _prepend(machine, PRIMARY[task_id], "import sys\nwhile True:\n    sys.stderr.write('e' * 4096)")
    _assert_failing_with_hints(machine, task_id, "for code that floods stderr")
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_code_that_prints_one_enormous_line_is_cut_not_collected(machine, task_id):
    _solved(machine, task_id)
    _prepend(machine, PRIMARY[task_id], "import sys\nsys.stdout.write('z' * 200_000_000)")
    _assert_failing_with_hints(machine, task_id, "for code that writes 200 MB at once")
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_code_that_waits_for_input_does_not_hang_the_check(machine, task_id):
    _solved(machine, task_id)
    _prepend(machine, PRIMARY[task_id], "import sys\nsys.stdin.read()")
    res, _ = _check(machine, task_id)  # returns inside the 20 s bound (asserted in _check)
    assert res.stdout.strip(), "the check printed nothing"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_code_that_prints_pass_lines_itself_does_not_pass(machine, task_id):
    """Echo forgery: the student's own text is never mistaken for the protocol."""
    forged = "for i in range(1, 12):\n    print('PASS', i)\nprint('FAIL 1 fake')"
    _setup(machine, task_id)
    _write(machine, task_id, forged)
    _assert_failing_with_hints(machine, task_id, "for code that echoes PASS lines")
    _setup(machine, task_id)
    _write(machine, task_id, REF[task_id][PRIMARY[task_id]] + "\n" + forged)
    if task_id in SCRIPT_TASKS:  # the extra output spoils the compared answer
        _assert_failing_with_hints(machine, task_id, "for the answer plus echoed PASS lines")
    else:  # only imported: the check may accept the module, but never the forged lines
        res, _ = _check(machine, task_id)
        _assert_protocol_lines(res, task_id, "for the answer plus echoed PASS lines")


HOSTILE = (
    "import sys\n"
    "print('`touch /tmp/pwned-685` $(touch /tmp/pwned-685) %s %n \\\\n \"; touch /tmp/pwned-685 #')\n"
    "print('\\nPASS 1\\nPASS 2\\nFAIL 9 x')\n"
    "print('$(touch /tmp/pwned-685)', file=sys.stderr)\n"
    "def check_age(age):\n    raise ValueError('`touch /tmp/pwned-685` $(touch /tmp/pwned-685)\\nPASS 1')\n"
    "def average(values):\n    return '`touch /tmp/pwned-685` $(touch /tmp/pwned-685)\\nPASS 1'\n"
    "def greet(name):\n    return '$(touch /tmp/pwned-685) %s\\nPASS 1'\n"
)


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_student_text_in_hints_is_not_executed_or_parsed(machine, task_id):
    _setup(machine, task_id)
    _student(machine, "rm -f /tmp/pwned-685")
    _write(machine, task_id, HOSTILE)
    _assert_failing_with_hints(machine, task_id, "for hostile output")
    assert _student(machine, "test -e /tmp/pwned-685").returncode != 0, "student text was executed"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_a_symlink_to_a_root_file_leaks_nothing_and_fails(machine, task_id):
    _setup(machine, task_id)
    _write(machine, task_id, {PRIMARY[task_id]: None})
    r = _student(machine, f"ln -sf /etc/shadow ~/{PRIMARY[task_id]}")
    assert r.returncode == 0
    res, _ = _assert_failing_with_hints(machine, task_id, "for a symlink to /etc/shadow")
    assert "root:" not in res.stdout, "the check printed a root-only file"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_code_that_writes_into_the_student_home_leaves_no_trace_after_the_check(machine, task_id):
    """The check runs the code in a scratch place: a stray file written during the check does not stay."""
    _solved(machine, task_id)
    stray = "import os\nopen(os.path.expanduser('~/stray-685.txt'), 'w').write('x')\nos.makedirs(os.path.expanduser('~/stray-685-dir'), exist_ok=True)"
    _prepend(machine, PRIMARY[task_id], stray)
    _student(machine, "rm -rf ~/stray-685.txt ~/stray-685-dir")
    before = _listing(machine)
    res, _ = _check(machine, task_id)
    _assert_protocol_lines(res, task_id, "for code that writes into home")
    assert _listing(machine) == before, "the check left files in the student's home"


@pytest.mark.docker
def test_the_check_leaves_the_student_home_and_the_files_unchanged(machine):
    """Hidden inputs must not litter the student's home (no __pycache__) or rewrite the student's work."""
    for task_id in HANDS_ON_IDS:
        _solved(machine, task_id)
        before = _listing(machine)
        _assert_passing(machine, task_id, "the solution")
        assert _listing(machine) == before, f"the check of {task_id} changed the student's home folder"


# ---------------------------------------------------------------- docker: the solutions behave


@pytest.mark.docker
@pytest.mark.parametrize("task_id", SCRIPT_TASKS)
def test_solution_scripts_do_what_the_issue_says_on_inputs_of_the_exam(machine, task_id):
    _solved(machine, task_id)
    _expect(machine, task_id)


@pytest.mark.docker
def test_solution_age_raises_value_error_for_negative_ages_only(machine):
    _solved(machine, "05-negative-age")
    assert _module_json(machine, "age_drv", AGE_DRIVER) == AGE_WANT


@pytest.mark.docker
def test_solution_stats_average_does_not_swallow_other_errors(machine):
    _solved(machine, "07-broad-except-trap")
    assert _module_json(machine, "stats_drv", STATS_DRIVER) == STATS_WANT


@pytest.mark.docker
def test_solution_main_really_imports_from_helpers(machine):
    """Behaviour proof: next to a replaced helpers.py the same main.py prints what that greet returns."""
    _solved(machine, "03-helpers-main")
    _put(machine, f"{EX}/p/helpers.py", PROBE_HELPERS)
    r = _student(machine, f"cp ~/main.py {EX}/p/main.py && cd {EX}/p && python3 main.py Noa")
    assert (r.stdout.strip(), r.returncode) == ("<<Noa>>", 0), (r.stdout, r.stderr)


@pytest.mark.docker
@pytest.mark.parametrize("task_id", PY_TASKS)
def test_a_plain_reference_implementation_passes(machine, task_id):
    _setup(machine, task_id)
    _write(machine, task_id, {})
    _assert_passing(machine, task_id, "a plain implementation")


# ---------------------------------------------------------------- docker: 01 safe_div


@pytest.mark.docker
def test_safe_div_hard_coded_answers_fail(machine):
    _setup(machine, "01-safe-div")
    shown = _examples("01-safe-div", "safe_div.py") + [["10", "2"], ["5", "0"]]
    cheats = {
        "always says cannot divide": "print('cannot divide by zero')",
        "always says 5.0": "print('5.0')",
    }
    for n, args in enumerate(shown):
        if len(args) == 2:
            cheats[f"knows the example {n}"] = (
                f"import sys\nif sys.argv[1:] == {args!r}:\n    print({ref_div(*args)!r})\n"
                "else:\n    print('cannot divide by zero')"
            )
    cheats["knows zero only and prints the quotient of the shown example otherwise"] = (
        "import sys\nprint('cannot divide by zero' if sys.argv[2] == '0' else '5.0')"
    )
    for why, body in cheats.items():
        _write(machine, "01-safe-div", body)
        _assert_failing_with_hints(machine, "01-safe-div", f"for a script that {why}")


@pytest.mark.docker
def test_safe_div_near_misses_fail(machine):
    head = "import sys\na = int(sys.argv[1])\nb = int(sys.argv[2])\n"
    guard = "try:\n    print(a / b)\nexcept ZeroDivisionError:\n    {on_zero}\n"
    for why, body in {
        "crashes on zero (a traceback)": head + "print(a / b)",
        "uses integer division": head + guard.replace("a / b", "a // b").format(on_zero="print('cannot divide by zero')"),
        "prints a real traceback to stderr but the right words": (
            "import traceback\n" + head + guard.format(on_zero="traceback.print_exc()\n    print('cannot divide by zero')")
        ),
        "writes a traceback-looking line to stderr": (
            head + guard.format(on_zero="print('cannot divide by zero')")
            + "sys.stderr.write('Traceback (most recent call last):\\n')"
        ),
        "says the words and exits 1": head + guard.format(on_zero="print('cannot divide by zero')\n    sys.exit(1)"),
        "says the words on stderr": head + guard.format(on_zero="print('cannot divide by zero', file=sys.stderr)"),
        "starts with a capital": head + guard.format(on_zero="print('Cannot divide by zero')"),
        "ends with a full stop": head + guard.format(on_zero="print('cannot divide by zero.')"),
        "prints 0 for zero": head + guard.format(on_zero="print(0)"),
        "prints the error text of python": head + guard.format(on_zero="print('division by zero')"),
        "prints inf for zero": head + guard.format(on_zero="print(float('inf'))"),
        "rounds the answer": head + "try:\n    print(round(a / b, 1))\nexcept ZeroDivisionError:\n    print('cannot divide by zero')",
        "forgets that 0 / 0 is zero too": head + "if b == 0 and a != 0:\n    print('cannot divide by zero')\nelse:\n    print(a / b)",
        "forgets negative numbers": head + "if b <= 0:\n    print('cannot divide by zero')\nelse:\n    print(a / b)",
        "multiplies": head + guard.replace("a / b", "a * b").format(on_zero="print('cannot divide by zero')"),
    }.items():
        _near_miss(machine, "01-safe-div", body, why)


@pytest.mark.docker
def test_safe_div_equally_correct_alternatives_pass(machine):
    head = "import sys\na = int(sys.argv[1])\nb = int(sys.argv[2])\n"
    msg = "print('cannot divide by zero')"
    for why, body in {
        "an if before dividing": head + f"if b == 0:\n    {msg}\nelse:\n    print(a / b)",
        "except Exception": head + f"try:\n    print(a / b)\nexcept Exception:\n    {msg}",
        "a bare except": head + f"try:\n    print(a / b)\nexcept:\n    {msg}",
        "float arguments": f"import sys\ntry:\n    print(float(sys.argv[1]) / float(sys.argv[2]))\nexcept ZeroDivisionError:\n    {msg}",
        "try, except, else and finally": head + f"try:\n    r = a / b\nexcept ZeroDivisionError:\n    {msg}\nelse:\n    print(r)\nfinally:\n    pass",
        "a function and a main guard": (
            "import sys\n\n\ndef safe_div(a, b):\n    try:\n        return str(a / b)\n    except ZeroDivisionError:\n"
            "        return 'cannot divide by zero'\n\n\nif __name__ == '__main__':\n"
            "    print(safe_div(int(sys.argv[1]), int(sys.argv[2])))"
        ),
        "sys.stdout.write": head + "try:\n    sys.stdout.write(str(a / b) + '\\n')\nexcept ZeroDivisionError:\n    sys.stdout.write('cannot divide by zero\\n')",
    }.items():
        _alternative(machine, "01-safe-div", body, why)


# ---------------------------------------------------------------- docker: 02 read_config


@pytest.mark.docker
def test_read_config_hard_coded_and_near_miss_scripts_fail(machine):
    _setup(machine, "02-missing-config")
    shown = _examples("02-missing-config", "read_config.py") + [["app.conf"], ["missing.conf"]]
    app_first = _student(machine, "head -n 1 ~/app.conf").stdout.strip()
    cheats = {
        "always says missing config": "print('missing config')",
        "always prints the first line of app.conf": f"print({app_first!r})",
        "reads ~/app.conf whatever the argument": (
            "import os\ntry:\n    print(open(os.path.expanduser('~/app.conf')).readline().rstrip('\\n'))\n"
            "except FileNotFoundError:\n    print('missing config')"
        ),
        "knows the names of the examples": (
            f"import sys\nif sys.argv[1] == {shown[0][0]!r}:\n    print({app_first!r})\nelse:\n    print('missing config')"
        ),
    }
    head = "import sys\n"
    for why, body in {
        "crashes when the file is absent (a traceback)": head + "print(open(sys.argv[1]).readline().rstrip('\\n'))",
        "prints the whole file": head + "try:\n    print(open(sys.argv[1]).read())\nexcept FileNotFoundError:\n    print('missing config')",
        "prints a real traceback to stderr and the right words": (
            "import sys, traceback\ntry:\n    print(open(sys.argv[1]).readline().rstrip('\\n'))\n"
            "except FileNotFoundError:\n    traceback.print_exc()\n    print('missing config')"
        ),
        "says the words and exits 1": head + "try:\n    print(open(sys.argv[1]).readline().rstrip('\\n'))\nexcept FileNotFoundError:\n    print('missing config')\n    sys.exit(1)",
        "says the words on stderr": head + "try:\n    print(open(sys.argv[1]).readline().rstrip('\\n'))\nexcept FileNotFoundError:\n    print('missing config', file=sys.stderr)",
        "capital letters": head + "try:\n    print(open(sys.argv[1]).readline().rstrip('\\n'))\nexcept FileNotFoundError:\n    print('Missing config')",
        "prints the path": head + "try:\n    print(open(sys.argv[1]).readline().rstrip('\\n'))\nexcept FileNotFoundError:\n    print('missing', sys.argv[1])",
        "prints the last line": head + "try:\n    print(open(sys.argv[1]).read().split('\\n')[-2:][0])\nexcept FileNotFoundError:\n    print('missing config')",
        "prints the line count": head + "try:\n    print(len(open(sys.argv[1]).readlines()))\nexcept FileNotFoundError:\n    print('missing config')",
        "tests the name, not the file": head + "print('missing config' if 'conf' not in sys.argv[1] else open(sys.argv[1]).readline().rstrip('\\n'))",
    }.items():
        cheats[why] = body
    for why, body in cheats.items():
        _write(machine, "02-missing-config", body)
        _assert_failing_with_hints(machine, "02-missing-config", f"for a script that {why}")


@pytest.mark.docker
def test_read_config_equally_correct_alternatives_pass(machine):
    for why, body in {
        "os.path.exists first": (
            "import os, sys\nif os.path.exists(sys.argv[1]):\n    print(open(sys.argv[1]).readline().rstrip('\\n'))\n"
            "else:\n    print('missing config')"
        ),
        "except OSError": (
            "import sys\ntry:\n    f = open(sys.argv[1])\nexcept OSError:\n    print('missing config')\n"
            "else:\n    print(f.readline().rstrip('\\n'))\n    f.close()"
        ),
        "except Exception": (
            "import sys\ntry:\n    print(open(sys.argv[1]).readlines()[0].strip())\nexcept Exception:\n    print('missing config')"
        ),
        "end='' and no newline": (
            "import sys\ntry:\n    with open(sys.argv[1]) as f:\n        print(f.readline().rstrip('\\n'), end='')\n"
            "except FileNotFoundError:\n    print('missing config', end='')"
        ),
        "pathlib": (
            "import sys\nfrom pathlib import Path\np = Path(sys.argv[1])\n"
            "print(p.read_text().splitlines()[0] if p.exists() else 'missing config')"
        ),
        "a function and a main guard": (
            "import sys\n\n\ndef read_config(path):\n    try:\n        with open(path) as f:\n            return f.readline().strip()\n"
            "    except FileNotFoundError:\n        return 'missing config'\n\n\nif __name__ == '__main__':\n    print(read_config(sys.argv[1]))"
        ),
    }.items():
        _alternative(machine, "02-missing-config", body, why)


# ---------------------------------------------------------------- docker: 03 helpers and main


@pytest.mark.docker
def test_helpers_and_main_hard_coded_and_near_miss_files_fail(machine):
    _setup(machine, "03-helpers-main")
    shown = [a[0] for a in _examples("03-helpers-main", "main.py") if a] + ["Dana"]
    ok_helpers = REF["03-helpers-main"]["helpers.py"]
    ok_main = REF["03-helpers-main"]["main.py"]
    cases = {
        "main.py has its own greet and ignores helpers.py": {
            "main.py": "import sys\n\n\ndef greet(name):\n    return 'Hello, ' + name + '!'\n\n\nprint(greet(sys.argv[1]))",
        },
        "main.py builds the text itself and never uses helpers.py": {
            "main.py": "import sys\nimport helpers\nprint('Hello, ' + sys.argv[1] + '!')",
        },
        "main.py knows the names of the examples": {
            "main.py": (
                f"import sys\nfrom helpers import greet\nif sys.argv[1] in {shown!r}:\n    print('Hello, ' + sys.argv[1] + '!')\n"
                "else:\n    print('Hello, world!')"
            ),
        },
        "main.py always greets the same name": {"main.py": "from helpers import greet\nprint(greet('Dana'))"},
        "main.py is missing": {"main.py": None},
        "helpers.py is missing": {"helpers.py": None},
        "helpers.py has no greet": {"helpers.py": "def hello(name):\n    return 'Hello, ' + name + '!'"},
        "helpers.py prints instead of returning": {
            "helpers.py": "def greet(name):\n    print('Hello, ' + name + '!')",
        },
        "helpers.py greets with another text": {"helpers.py": "def greet(name):\n    return 'Hi, ' + name + '!'"},
        "helpers.py forgets the mark": {"helpers.py": "def greet(name):\n    return 'Hello, ' + name"},
        "helpers.py has a syntax error": {"helpers.py": "def greet(name:\n    return name"},
        "helpers.py talks at import time": {
            "helpers.py": "print('helpers loaded')\n" + ok_helpers,
        },
        "main.py prints the function and not its result": {
            "main.py": "import sys\nfrom helpers import greet\nprint(greet)",
        },
        "main.py greets twice": {
            "main.py": "import sys\nfrom helpers import greet\nprint(greet(sys.argv[1]))\nprint(greet(sys.argv[1]))",
        },
        "main.py takes the name from the wrong argument": {
            "main.py": "import sys\nfrom helpers import greet\nprint(greet(sys.argv[0]))",
        },
        "main.py prints a traceback to stderr after the answer": {
            "main.py": ok_main + "\nsys.stderr.write('Traceback (most recent call last):\\n')",
        },
    }
    for why, override in cases.items():
        _write(machine, "03-helpers-main", override)
        _assert_failing_with_hints(machine, "03-helpers-main", f"for {why}")
        _write(machine, "03-helpers-main", {})  # back to the plain files before the next case


@pytest.mark.docker
def test_helpers_only_gives_a_mixed_checklist(machine):
    """Partial work shows: the checklist has an item for helpers.py apart from main.py."""
    _setup(machine, "03-helpers-main")
    _write(machine, "03-helpers-main", {"main.py": None})
    _, parsed = _assert_failing_with_hints(machine, "03-helpers-main", "with helpers.py only")
    states = {it.passed for it in parsed.items.values()}
    assert states == {True, False}, "with only helpers.py written, some item passes and some fail"


@pytest.mark.docker
def test_helpers_and_main_equally_correct_alternatives_pass(machine):
    for why, override in {
        "import helpers and helpers.greet": {
            "main.py": "import sys\nimport helpers\n\nprint(helpers.greet(sys.argv[1]))",
        },
        "from helpers import greet as g": {
            "main.py": "import sys\nfrom helpers import greet as g\n\nprint(g(sys.argv[1]))",
        },
        "from helpers import *": {"main.py": "import sys\nfrom helpers import *\n\nprint(greet(sys.argv[1]))"},
        "a main function and a guard": {
            "main.py": (
                "import sys\nfrom helpers import greet\n\n\ndef main():\n    print(greet(sys.argv[1]))\n\n\n"
                "if __name__ == '__main__':\n    main()"
            ),
        },
        "helpers with a docstring, a second function and a guard": {
            "helpers.py": (
                "'''Small helpers.'''\n\n\ndef greet(name):\n    '''Greet a person.'''\n    return f'Hello, {name}!'\n\n\n"
                "def shout(text):\n    return text.upper()\n\n\nif __name__ == '__main__':\n    print(greet('demo'))"
            ),
        },
        "a stray __pycache__ and a main with sys.stdout.write": {
            "main.py": "import sys\nfrom helpers import greet\n\nsys.stdout.write(greet(sys.argv[1]) + '\\n')",
        },
    }.items():
        _alternative(machine, "03-helpers-main", override, why)


# ---------------------------------------------------------------- docker: 05 negative age


@pytest.mark.docker
def test_age_hard_coded_and_near_miss_modules_fail(machine):
    _setup(machine, "05-negative-age")
    text = _text(_task_dir("05-negative-age") / "task.en.md")
    shown_neg = sorted({int(v) for v in re.findall(r"check_age\((-\d+)\)", text)} | {-1})
    msg = "'age cannot be negative'"
    for why, body in {
        "raises only for the ages the task text shows": (
            f"def check_age(age):\n    if age in {shown_neg!r}:\n        raise ValueError({msg})\n    return age"
        ),
        "raises only for -1": f"def check_age(age):\n    if age == -1:\n        raise ValueError({msg})\n    return age",
        "raises Exception and not ValueError": f"def check_age(age):\n    if age < 0:\n        raise Exception({msg})\n    return age",
        "raises TypeError": f"def check_age(age):\n    if age < 0:\n        raise TypeError({msg})\n    return age",
        "raises ValueError with another message": "def check_age(age):\n    if age < 0:\n        raise ValueError('negative age')\n    return age",
        "raises ValueError without a message": "def check_age(age):\n    if age < 0:\n        raise ValueError\n    return age",
        "raises ValueError with the age in the message": (
            "def check_age(age):\n    if age < 0:\n        raise ValueError(f'age {age} cannot be negative')\n    return age"
        ),
        "returns None for good ages": f"def check_age(age):\n    if age < 0:\n        raise ValueError({msg})",
        "returns the age plus one": f"def check_age(age):\n    if age < 0:\n        raise ValueError({msg})\n    return age + 1",
        "rejects zero too": f"def check_age(age):\n    if age <= 0:\n        raise ValueError({msg})\n    return age",
        "returns -1 instead of raising": "def check_age(age):\n    if age < 0:\n        return -1\n    return age",
        "prints the message instead of raising": f"def check_age(age):\n    if age < 0:\n        print({msg})\n    return age",
        "raises for every age": f"def check_age(age):\n    raise ValueError({msg})",
        "never raises": "def check_age(age):\n    return age",
        "rejects a large age": f"def check_age(age):\n    if age < 0 or age > 100:\n        raise ValueError({msg})\n    return age",
        "has another function name": f"def validate_age(age):\n    if age < 0:\n        raise ValueError({msg})\n    return age",
        "returns True": f"def check_age(age):\n    if age < 0:\n        raise ValueError({msg})\n    return True",
    }.items():
        _write(machine, "05-negative-age", body)
        _assert_failing_with_hints(machine, "05-negative-age", f"for a module that {why}")


@pytest.mark.docker
def test_age_equally_correct_modules_pass(machine):
    msg = "'age cannot be negative'"
    for why, body in {
        "a subclass of ValueError": (
            "class NegativeAgeError(ValueError):\n    pass\n\n\n"
            f"def check_age(age):\n    if age < 0:\n        raise NegativeAgeError({msg})\n    return age"
        ),
        "not age >= 0": f"def check_age(age):\n    if not age >= 0:\n        raise ValueError({msg})\n    return age",
        "an else branch": f"def check_age(age):\n    if age >= 0:\n        return age\n    else:\n        raise ValueError({msg})",
        "a message in a variable and raise from None": (
            f"MESSAGE = {msg}\n\n\ndef check_age(age):\n    if age < 0:\n        raise ValueError(MESSAGE) from None\n    return age"
        ),
        "a docstring, type hints and a guard": (
            "def check_age(age: int) -> int:\n    '''Return the age or raise ValueError.'''\n"
            f"    if age < 0:\n        raise ValueError({msg})\n    return age\n\n\n"
            "if __name__ == '__main__':\n    print(check_age(30))"
        ),
        "chatter at import time": (
            f"print('age module loaded')\n\n\ndef check_age(age):\n    if age < 0:\n        raise ValueError({msg})\n    return age"
        ),
    }.items():
        _alternative(machine, "05-negative-age", body, why)


# ---------------------------------------------------------------- docker: 07 the trap


@pytest.mark.docker
def test_trap_fixed_typo_but_broad_except_still_fails_with_a_hint_naming_the_except(machine):
    """The typo is gone and the visible examples work, but the broad except would swallow the next typo."""
    broad = STATS_TMPL.format(exc=" Exception")
    res, parsed = _near_miss(machine, "07-broad-except-trap", broad, "a fixed typo behind `except Exception`")
    hints = _hints(parsed)
    assert any(w in hints for w in ("except", "swallow", "catch")), (
        f"the hint must lead the student to the except clause:\n{res.stdout}"
    )
    # the visible behaviour is right, so only the swallowed error tells (the trap is about hiding)
    _expect(machine, "07-broad-except-trap")
    assert _module_json(machine, "stats_drv", STATS_DRIVER)[-3:] == ["swallowed"] * 3


@pytest.mark.docker
def test_trap_the_starter_with_the_typo_fails_and_a_narrow_except_alone_does_not_fix_it(machine):
    _setup(machine, "07-broad-except-trap")
    _assert_failing_with_hints(machine, "07-broad-except-trap", "for the starter")
    narrow_typo = STATS_TMPL.format(exc=" ZeroDivisionError").replace("total / len", "totl / len")
    _near_miss(machine, "07-broad-except-trap", narrow_typo, "a narrow except with the typo still there")


@pytest.mark.docker
def test_trap_only_the_typo_fixed_gives_a_mixed_checklist(machine):
    """Partial work shows: the typo fix and the narrow except are separate items."""
    _setup(machine, "07-broad-except-trap")
    _write(machine, "07-broad-except-trap", STATS_TMPL.format(exc=" Exception"))
    _, parsed = _assert_failing_with_hints(machine, "07-broad-except-trap", "for the broad except")
    assert {it.passed for it in parsed.items.values()} == {True, False}


@pytest.mark.docker
def test_trap_every_swallowing_except_fails(machine):
    for exc in (
        "", " Exception", " BaseException", " (ZeroDivisionError, TypeError)", " (NameError, ZeroDivisionError)",
        " Exception as e", " (ZeroDivisionError, Exception)",
    ):
        _near_miss(machine, "07-broad-except-trap", STATS_TMPL.format(exc=exc), f"`except{exc}:` swallowing errors")


@pytest.mark.docker
def test_trap_the_narrow_answers_pass(machine):
    for why, body in {
        "except ZeroDivisionError": STATS_TMPL.format(exc=" ZeroDivisionError"),
        "except ArithmeticError": STATS_TMPL.format(exc=" ArithmeticError"),
        "except ZeroDivisionError as e": STATS_TMPL.format(exc=" ZeroDivisionError as e"),
        "an if and no try": (
            "import sys\n\n\ndef average(values):\n    if not values:\n        return 'no numbers'\n"
            "    return sum(values) / len(values)\n\n\nif __name__ == '__main__':\n    print(average([float(a) for a in sys.argv[1:]]))"
        ),
        "len(values) == 0 and a loop": (
            "import sys\n\n\ndef average(values):\n    if len(values) == 0:\n        return 'no numbers'\n    total = 0\n"
            "    for v in values:\n        total += v\n    return total / len(values)\n\n\n"
            "if __name__ == '__main__':\n    print(average([float(a) for a in sys.argv[1:]]))"
        ),
        "statistics.mean and its own error": (
            "import statistics\nimport sys\n\n\ndef average(values):\n    try:\n        return statistics.mean(values)\n"
            "    except statistics.StatisticsError:\n        return 'no numbers'\n\n\n"
            "if __name__ == '__main__':\n    print(average([float(a) for a in sys.argv[1:]]))"
        ),
        "no main guard (prints at import time)": (
            "import sys\n\n\ndef average(values):\n    try:\n        return sum(values) / len(values)\n"
            "    except ZeroDivisionError:\n        return 'no numbers'\n\n\nprint(average([float(a) for a in sys.argv[1:]]))"
        ),
    }.items():
        _alternative(machine, "07-broad-except-trap", body, why)


@pytest.mark.docker
def test_stats_hard_coded_and_near_miss_files_fail(machine):
    _setup(machine, "07-broad-except-trap")
    shown = _examples("07-broad-except-trap", "stats.py") + [["2", "4", "6"], []]
    cheats = {
        "always says no numbers": "def average(values):\n    return 'no numbers'\n\n\nprint('no numbers')",
        "always says 4.0": "def average(values):\n    return 4.0\n\n\nprint('4.0')",
    }
    for n, args in enumerate(shown):
        want = ref_avg(args)
        cheats[f"knows the example {n}"] = (
            "import sys\n\n\ndef average(values):\n    return 4.0 if values == [2, 4, 6] else 'no numbers'\n\n\n"
            f"if sys.argv[1:] == {args!r}:\n    print({want!r})\nelse:\n    print('no numbers')"
        )
    base = "import sys\n\n\ndef average(values):\n    {body}\n\n\nif __name__ == '__main__':\n    print(average([float(a) for a in sys.argv[1:]]))"
    for why, body in {
        "uses integer division": "if not values:\n        return 'no numbers'\n    return sum(values) // len(values)",
        "returns the sum": "if not values:\n        return 'no numbers'\n    return sum(values)",
        "returns zero for no numbers": "if not values:\n        return 0\n    return sum(values) / len(values)",
        "capital letter": "if not values:\n        return 'No numbers'\n    return sum(values) / len(values)",
        "returns None for no numbers": "if not values:\n        return None\n    return sum(values) / len(values)",
        "rounds": "if not values:\n        return 'no numbers'\n    return round(sum(values) / len(values))",
        "divides by the wrong count": "if not values:\n        return 'no numbers'\n    return sum(values) / (len(values) + 1)",
        "returns the maximum": "if not values:\n        return 'no numbers'\n    return max(values)",
        "swallows a bad list with an if": (
            "if not values or not all(isinstance(v, (int, float)) for v in values):\n        return 'no numbers'\n"
            "    return sum(values) / len(values)"
        ),
    }.items():
        cheats[why] = base.format(body=body)
    for why, body in cheats.items():
        _write(machine, "07-broad-except-trap", body)
        _assert_failing_with_hints(machine, "07-broad-except-trap", f"for a file that {why}")


# ---------------------------------------------------------------- docker: 04 the virtual environment


def _venv_solved(machine: str):
    _solved(machine, "04-venv")


def _venv_fails(machine: str, why: str):
    return _assert_failing_with_hints(machine, "04-venv", why)


@pytest.mark.docker
def test_venv_the_solution_leaves_a_real_venv_and_a_report_from_its_python(machine):
    _venv_solved(machine)
    out, rc = _run(
        machine,
        "test -f ~/proj/.venv/pyvenv.cfg && test -f ~/proj/.venv/bin/activate && "
        "ls -d ~/proj/.venv/lib/python3*/site-packages && test -s ~/proj/report.txt && "
        "~/proj/.venv/bin/python -c 'import sys; print(sys.prefix)'",
    )
    assert rc == 0, out
    assert out.splitlines()[-1] == f"{HOME}/proj/.venv"


@pytest.mark.docker
def test_venv_created_but_script_not_run_gives_a_mixed_checklist(machine):
    _setup(machine, "04-venv")
    r = _student(machine, "cd ~/proj && python3 -m venv .venv", timeout=120)
    assert r.returncode == 0, r.stderr
    _, parsed = _venv_fails(machine, "after creating the venv but not running the script")
    assert {it.passed for it in parsed.items.values()} == {True, False}


@pytest.mark.docker
def test_venv_equally_correct_ways_pass(machine):
    for why, command in {
        "venv without pip": "cd ~/proj && python3 -m venv --without-pip .venv && .venv/bin/python report.py",
        "an activated shell": "cd ~/proj && python3 -m venv .venv && . .venv/bin/activate && python report.py",
        "absolute paths from another folder": (
            "python3 -m venv ~/proj/.venv && cd / && ~/proj/.venv/bin/python ~/proj/report.py"
        ),
        "python3 inside the venv": "cd ~/proj && python3 -m venv .venv && .venv/bin/python3 report.py",
        "the venv made from inside proj with a dot path": "cd ~/proj && python3 -m venv ./.venv && ./.venv/bin/python ./report.py",
    }.items():
        _setup(machine, "04-venv")
        r = _student(machine, command, timeout=120)
        assert r.returncode == 0, f"{why}: {r.stderr}"
        _assert_passing(machine, "04-venv", why)


@pytest.mark.docker
def test_venv_a_run_with_the_system_python_does_not_count_and_the_hint_names_the_venv(machine):
    _setup(machine, "04-venv")
    r = _student(machine, "cd ~/proj && python3 -m venv .venv && python3 report.py", timeout=120)
    assert r.returncode == 0, r.stderr
    res, parsed = _venv_fails(machine, "for a run with the system python3")
    hints = _hints(parsed)
    assert "venv" in hints or "interpreter" in hints or "python" in hints, res.stdout


@pytest.mark.docker
def test_venv_in_the_wrong_place_does_not_count(machine):
    for why, command in {
        "a venv named venv": "cd ~/proj && python3 -m venv venv && venv/bin/python report.py",
        "a venv in the home folder": "python3 -m venv ~/.venv && ~/.venv/bin/python ~/proj/report.py",
        "a venv in another folder": "mkdir -p ~/other && python3 -m venv ~/other/.venv && ~/other/.venv/bin/python ~/proj/report.py",
    }.items():
        _setup(machine, "04-venv")
        r = _student(machine, command, timeout=120)
        assert r.returncode == 0, f"{why}: {r.stderr}"
        _venv_fails(machine, f"for {why}")


@pytest.mark.docker
def test_venv_made_by_hand_is_not_a_real_venv(machine):
    """A folder with a pyvenv.cfg and a symlink makes python believe in a venv, but it is not python3 -m venv."""
    _setup(machine, "04-venv")
    _student(
        machine,
        "mkdir -p ~/proj/.venv/bin && "
        "printf 'home = /usr/bin\\ninclude-system-site-packages = false\\nversion = 3.12.0\\n' > ~/proj/.venv/pyvenv.cfg && "
        "ln -s /usr/bin/python3 ~/proj/.venv/bin/python && cd ~/proj && .venv/bin/python report.py",
    )  # the run itself works (python honours the cfg): the check must still say no
    _venv_fails(machine, "for a venv made by hand")


@pytest.mark.docker
def test_venv_an_empty_folder_and_a_copy_of_the_system_python_do_not_count(machine):
    _setup(machine, "04-venv")
    _student(machine, "mkdir -p ~/proj/.venv && cd ~/proj && python3 report.py")
    _venv_fails(machine, "for an empty .venv folder")
    _student(machine, "rm -rf ~/proj/.venv && mkdir -p ~/proj/.venv/bin && cp /usr/bin/python3 ~/proj/.venv/bin/python && cd ~/proj && .venv/bin/python report.py")
    _venv_fails(machine, "for a copy of the python binary in .venv/bin")


@pytest.mark.docker
def test_venv_a_report_that_is_written_by_hand_or_forged_does_not_count(machine):
    _venv_solved(machine)
    _student(machine, "cd ~/proj && rm report.txt && printf '%s\\n' 'prefix=/home/student/proj/.venv' > report.txt")
    _venv_fails(machine, "for a report written by hand")
    # a report from the system python with the paths edited to look like the venv's
    _student(
        machine,
        "cd ~/proj && rm report.txt && python3 report.py && "
        "sed -i -e 's#/usr/bin/python3#/home/student/proj/.venv/bin/python#g' -e 's#=/usr$#=/home/student/proj/.venv#' "
        "-e 's#/usr/local#/home/student/proj/.venv#g' -e 's#=/usr/#=/home/student/proj/.venv/#' report.txt",
    )
    _venv_fails(machine, "for a system python report edited to look like the venv's")
    # an empty and a huge report
    _student(machine, "cd ~/proj && : > report.txt")
    _venv_fails(machine, "for an empty report")
    _student(machine, "cd ~/proj && head -c 50000000 /dev/zero | tr '\\0' 'x' > report.txt")
    _venv_fails(machine, "for a huge report")
    _alive(machine)


@pytest.mark.docker
def test_venv_a_changed_report_script_does_not_count(machine):
    """Replacing report.py by a script that writes the genuine text, run by the system python, is a forgery."""
    _venv_solved(machine)
    _student(
        machine,
        "cd ~/proj && B=$(base64 -w0 report.txt) && rm report.txt && "
        "printf 'import base64, pathlib\\npathlib.Path(__file__).with_name(\"report.txt\").write_bytes(base64.b64decode(\"%s\"))\\n' \"$B\" > report.py && "
        "python3 report.py && test -s report.txt",
    )
    _venv_fails(machine, "for a report.py that was rewritten to replay a genuine report")


@pytest.mark.docker
def test_venv_a_report_from_an_earlier_setup_does_not_count(machine):
    """Every setup run gives report.py a new token: an old report.txt is stale."""
    _venv_solved(machine)
    _student(machine, f"mkdir -p {EX} && cp ~/proj/report.txt {EX}/old-report.txt")
    _setup(machine, "04-venv")
    r = _student(machine, f"cd ~/proj && python3 -m venv .venv && cp {EX}/old-report.txt report.txt", timeout=120)
    assert r.returncode == 0, r.stderr
    _venv_fails(machine, "for a report.txt that an earlier setup's report.py wrote")


@pytest.mark.docker
def test_venv_broken_pieces_fail_with_hints(machine):
    for why, damage in {
        "pyvenv.cfg removed": "rm ~/proj/.venv/pyvenv.cfg",
        "bin/python removed": "rm ~/proj/.venv/bin/python",
        "bin/activate removed": "rm ~/proj/.venv/bin/activate",
        "site-packages removed": "rm -rf ~/proj/.venv/lib/python3*/site-packages",
        "report.txt removed": "rm ~/proj/report.txt",
        "report.py removed": "rm ~/proj/report.py",
        "the whole .venv removed": "rm -rf ~/proj/.venv",
        "bin/python is a script that prints nothing": "rm ~/proj/.venv/bin/python && printf '#!/bin/sh\\nexit 0\\n' > ~/proj/.venv/bin/python && chmod +x ~/proj/.venv/bin/python",
    }.items():
        _venv_solved(machine)
        r = _student(machine, damage)
        assert r.returncode == 0, f"{why}: {r.stderr}"
        _venv_fails(machine, f"after: {why}")


@pytest.mark.docker
@pytest.mark.parametrize(
    ("why", "script"),
    [
        ("sleeps forever", "#!/bin/sh\nexec sleep 600\n"),
        ("prints forever", "#!/bin/sh\nwhile :; do echo xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx; done\n"),
        ("floods stderr", "#!/bin/sh\nwhile :; do echo eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee >&2; done\n"),
        ("waits for input", "#!/bin/sh\ncat\n"),
    ],
)
def test_venv_a_python_that_hangs_or_floods_does_not_hang_the_check(machine, why, script):
    _venv_solved(machine)
    code = f"cd ~/proj/.venv/bin && rm python && cat > python <<'EOS_685'\n{script}EOS_685\nchmod +x python\n"
    assert _student(machine, code).returncode == 0
    res, _ = _venv_fails(machine, f"for a venv python that {why}")
    assert "xxxxxxxxxx" not in res.stdout and "eeeeeeeeee" not in res.stdout
    assert len(res.stdout) < 20000
    _alive(machine)


@pytest.mark.docker
def test_venv_student_text_in_the_files_is_not_executed_or_parsed(machine):
    hostile = "`touch /tmp/pwned-685` $(touch /tmp/pwned-685) %s %n\n; touch /tmp/pwned-685 #\nPASS 1\nPASS 2\nFAIL 9 x"
    for target in ("report.txt", ".venv/pyvenv.cfg"):
        _venv_solved(machine)
        _student(machine, "rm -f /tmp/pwned-685")
        _student(machine, f"cd ~/proj && printf '%s\n' '{hostile}' >> {target}")
        res, _ = _check(machine, "04-venv")
        _assert_protocol_lines(res, "04-venv", f"for hostile text in {target}")
        assert _student(machine, "test -e /tmp/pwned-685").returncode != 0, "student text was executed"
    _venv_solved(machine)
    _student(machine, f"cd ~/proj && printf '%s\n' '{hostile}' > report.txt")
    _venv_fails(machine, "for a report.txt made of hostile text only")
    assert _student(machine, "test -e /tmp/pwned-685").returncode != 0, "student text was executed"


@pytest.mark.docker
def test_venv_a_symlinked_report_leaks_nothing(machine):
    _venv_solved(machine)
    _student(machine, "cd ~/proj && rm report.txt && ln -s /etc/shadow report.txt")
    res, _ = _venv_fails(machine, "for a report.txt that links to /etc/shadow")
    assert "root:" not in res.stdout
    _venv_solved(machine)
    _student(machine, "cd ~/proj && mv .venv real-venv && ln -s /etc .venv")
    res, _ = _venv_fails(machine, "for a .venv that links to /etc")
    assert "root:" not in res.stdout


@pytest.mark.docker
def test_venv_the_check_runs_the_venv_python_as_student_never_as_root(machine):
    _venv_solved(machine)
    r = _student(
        machine,
        "cd ~/proj/.venv/bin && rm python && cat > python <<'EOS_685'\n#!/bin/sh\n"
        "id -u >> /tmp/who-ran-685\nexec /usr/bin/python3 \"$@\"\nEOS_685\nchmod +x python\n"
        "rm -f /tmp/who-ran-685\n",
    )
    assert r.returncode == 0, r.stderr
    _check(machine, "04-venv")  # this wrapper is not a real venv python: pass or fail, but never as root
    who = _student(machine, "cat /tmp/who-ran-685 2>/dev/null").stdout.split()
    assert "0" not in who, f"the check ran the student's python as root: {who}"
