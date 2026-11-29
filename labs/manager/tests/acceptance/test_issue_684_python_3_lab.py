"""Acceptance tests for issue #684: lab content "Python 3: lists, dictionaries, sets and tuples" (en + he), lesson 17 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/python/python-3/lab.yaml   course dir `python`, lab id `python-3`. module: 2,
    lesson: 17 (D191 v2 numbering), image: term, sudo: false (explicit key), status: published,
    no internet, time_limit_min 45. The student has no sudo.

Tasks (ids and order are fixed; kind in brackets; the file the student writes in brackets)
    01-word-count     [hands-on]  ~/wordcount.py FILE   prints the most common word of FILE
    02-dedupe         [hands-on]  ~/dedupe.py W...      prints the arguments without duplicates, first
                                  occurrence kept, original order, separated by one space
                                  (`pear apple pear fig apple` prints `pear apple fig`)
    03-common-names   [hands-on]  ~/common.py F1 F2     prints the names that are in both files, sorted
                                  alphabetically, one per line
    04-sort-scores    [hands-on]  ~/scores.py N:S...    arguments are name:score pairs (a score is a
                                  whole number, may be negative; scores in one run are all different);
                                  prints `name score` lines, highest score first
                                  (`dana:70 omer:95 noa:80` prints `omer 95`, `noa 80`, `dana 70`)
    05-merge-dicts    [hands-on]  ~/merge.py A B        A and B are dicts written `k=v,k=v` (keys and
                                  values are plain strings); prints the merge as `k=v,k=v` where B
                                  wins on shared keys, keys in the order a dict merge gives (the keys
                                  of A first, then the new keys of B)
                                  (`a=1,b=2` and `b=3,c=4` print `a=1,b=3,c=4`)
    06-tuple-quiz     [quiz]      `t = (1, 2, 3)` then `t[0] = 9`: it raises a TypeError
    07-default-trap   [hands-on]  ~/basket.py defines `add_item(item, items=None)`: returns a list
                                  that holds the items of `items` (if given) followed by `item`.
                                  The deliberate trap (D191): the naive `def add_item(item, items=[])`
                                  shares one list between calls (`add_item("a")` then `add_item("b")`
                                  gives `["a", "b"]`). The task text does not say "default", "mutable"
                                  or `None`; solution.en.md explains the shared default list, shows
                                  `items=None`, and the hint of the failing check names the default.

Script contract (wordcount, dedupe, common, scores, merge)
    Run as `python3 ~/<name>.py <args>` (no x bit, no shebang needed), print the answer on stdout,
    exit 0, read no stdin. Output is compared with trailing whitespace trimmed (a final newline or
    not, and `print("\\n".join(...))` for an empty answer, all pass).
    wordcount: FILE holds lowercase words separated by blanks and newlines; the most common word is
    unique in every input. `setup.sh` writes ~/text.txt (words randomised per run; the student can read
    it) and the task text shows `python3 wordcount.py text.txt`. common: a name is one line, case
    sensitive, blank lines are ignored, a name that repeats is printed once, nothing in common prints
    nothing. `setup.sh` writes ~/a.txt and ~/b.txt (fake names, at least two in common, randomised),
    the task text shows `python3 common.py a.txt b.txt`. dedupe, scores and merge show at least one
    `python3 <script> <args>` example in a code span.

Module contract (basket.py): importing it may print (that is harmless); `add_item` is called
    as `add_item("a")`, `add_item("c", ["x"])` and `add_item("e", items=["y"])`.

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md, setup.sh, check.sh, and the exam-only `solution.sh` (commands that solve the
    task, run as `student` through a login shell; it writes the file into the home folder with a
    heredoc). The validator and loader ignore it. All .sh files: LF endings, `#!/bin/sh` or
    `#!/bin/bash` (or `/usr/bin/env`) shebang, mode 0755 in git.

check.sh protocol (spec section 7, asserted exactly): runs as root (no capabilities beyond
    SETUID/SETGID), finishes in under 20 s, prints `PASS <n>` or `FAIL <n> <hint>` per checklist
    item (N >= 2), exactly one such line per item, exit 0 only when all pass, every FAIL line carries
    a non-empty hint. The student's code is run as `student` (su/setpriv/runuser), under `timeout`,
    with the output capped inside the producing process (the file contains `head -c`). Student text
    in a hint goes through `printf '%s'`. setup.sh: run as root, exit 0, self-contained, idempotent,
    removes the student's file (so a re-run brings the task back to failing).

Hidden inputs (D191): the check runs the student's code on inputs that are in no task text, so a
    hard-coded answer fails; equally correct implementations pass.

Quizzes: `question` and `options` in en and he, `correct` an int index. 06: the question shows
    `t = (1, 2, 3)` and `t[0] = 9`; only the correct option names `TypeError`; distractors say that
    t becomes `(9, 2, 3)` and that nothing happens.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags (the #12
exam's `machine` fixture). Students are fake; no real student data in fixtures.
"""
# ruff: noqa: F811, E501
import base64
import re
import shlex
import subprocess
import sys
import time
from collections import Counter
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
LAB_DIR = CONTENT_ROOT / "python" / "python-3"
LAB_ID = "python-3"
LAB_KEY = "python/python-3"

TASKS = [
    ("01-word-count", "hands-on"),
    ("02-dedupe", "hands-on"),
    ("03-common-names", "hands-on"),
    ("04-sort-scores", "hands-on"),
    ("05-merge-dicts", "hands-on"),
    ("06-tuple-quiz", "quiz"),
    ("07-default-trap", "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
SCRIPT_TASKS = {
    "01-word-count": "wordcount.py",
    "02-dedupe": "dedupe.py",
    "03-common-names": "common.py",
    "04-sort-scores": "scores.py",
    "05-merge-dicts": "merge.py",
    "07-default-trap": "basket.py",
}
TEXT_PINS = {
    "01-word-count": ["wordcount.py", "text.txt"],
    "02-dedupe": ["dedupe.py"],
    "03-common-names": ["common.py", "a.txt", "b.txt"],
    "04-sort-scores": ["scores.py"],
    "05-merge-dicts": ["merge.py"],
    "07-default-trap": ["basket.py", "add_item"],
}
HEBREW = re.compile("[֐-׿]")
EX = "/tmp/ex684"


# ---------------------------------------------------------------- reference behaviour (host side)


def ref_wordcount(text: str) -> str:
    return Counter(text.split()).most_common(1)[0][0]


def _names(text: str) -> set[str]:
    return {line.strip() for line in text.splitlines() if line.strip()}


def ref_common(a: str, b: str) -> str:
    return "\n".join(sorted(_names(a) & _names(b)))


def ref_dedupe(args: list[str]) -> str:
    return " ".join(dict.fromkeys(args))


def ref_scores(args: list[str]) -> str:
    pairs = [(n, int(s)) for n, s in (a.rsplit(":", 1) for a in args)]
    return "\n".join(f"{n} {s}" for n, s in sorted(pairs, key=lambda p: -p[1]))


def _parse_dict(arg: str) -> dict[str, str]:
    return dict(kv.split("=", 1) for kv in arg.split(",") if kv)


def ref_merge(args: list[str]) -> str:
    merged = {**_parse_dict(args[0]), **_parse_dict(args[1])}
    return ",".join(f"{k}={v}" for k, v in merged.items())


# hidden inputs: in no task text
WORD_FILES = [
    "the cat saw the dog and the bird\nthe end\n",
    "zebra apple apple zebra mango apple",
    "solo\n",
    "kiwi\nplum kiwi\n\nplum kiwi\n\n",
    "aa bb aa\ncc cc cc cc\ndd\n",
    "x y z\ny z\nz\n",
]
COMMON_PAIRS = [
    ("dana\nomer\nnoa\nriv\n", "riv\ndana\nlior\n"),
    ("alef\nbet\n", "gimel\ndalet\n"),
    ("tal\ntal\nOren\n\n", "oren\nTal\ntal\n\n"),
    ("yoni\namir\nzoe\nbo\n", "zoe\nbo\namir\n"),
]
DEDUPE_ARGS = [
    ["pear", "apple", "pear", "fig", "apple"],
    ["x"],
    ["b", "a", "b", "a", "c"],
    ["q", "r", "s"],
    ["zed", "zed", "zed"],
    ["9", "3", "9", "1", "3", "7"],
    ["kiwi", "date", "kiwi", "banana", "cherry", "date", "apple"],
]
SCORES_ARGS = [
    ["dana:70", "omer:95", "noa:80"],
    ["a:1"],
    ["x:10", "y:9", "z:100"],
    ["p:-5", "q:0", "r:-10"],
    ["tom:12", "eve:7", "sam:31", "ann:25"],
]
MERGE_ARGS = [
    ["a=1,b=2", "b=3,c=4"],
    ["x=1", "y=2"],
    ["k=old,m=1", "k=new"],
    ["q=1,p=2", "p=9,r=7"],
    ["n=10", "n=2"],
]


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
    spans = _code_spans(_text(_task_dir(task_id) / "task.en.md"))
    for span in spans:
        for line in span.splitlines():
            m = re.search(rf"python3\s+(?:~/)?{re.escape(script)}\s+(.+)$", line.strip())
            if m:
                out.append(shlex.split(m.group(1)))
    return out


# ---------------------------------------------------------------- non-docker: validator and shape


def test_validator_accepts_the_lab_with_no_errors():
    res = _load()
    assert LAB_KEY not in res.errors, res.errors.get(LAB_KEY)
    assert LAB_ID in res.labs, f"{LAB_ID} not loaded; all errors: {res.errors}"


def test_lab_is_module_2_lesson_17_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (2, 17)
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


def test_quiz_correct_option_is_not_always_the_first():
    """Not every quiz may have `correct: 0`: the right answer must not always be first."""
    quizzes = [t for t in _raw()["tasks"] if t.get("kind") == "quiz"]
    assert quizzes
    assert any(t.get("correct") != 0 for t in quizzes), "every quiz has `correct: 0`"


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
        ("01-word-count", "wordcount.py"),
        ("02-dedupe", "dedupe.py"),
        ("03-common-names", "common.py"),
        ("04-sort-scores", "scores.py"),
        ("05-merge-dicts", "merge.py"),
    ],
)
def test_task_text_shows_a_command_example(task_id, script):
    assert _examples(task_id, script), f"{task_id}/task.en.md shows no `python3 {script} ...` example"
    assert any(
        f"python3 {script}" in s for s in _code_spans(_text(_task_dir(task_id) / "task.he.md"))
    ), f"{task_id}/task.he.md shows no `python3 {script} ...` example"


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
    for task_id, script in SCRIPT_TASKS.items():
        code = _text(_task_dir(task_id) / "solution.sh")
        assert script in code, f"{task_id}/solution.sh never mentions {script}"
        assert "sudo" not in code


def test_the_trap_is_not_given_away_in_the_task_text_but_explained_in_the_solution():
    d = _task_dir("07-default-trap")
    task_text = _text(d / "task.en.md").lower()
    for word in ("none", "mutable", "default"):
        assert word not in task_text, f"task 07 must not give away the trap (it says {word!r})"
    solution = _text(d / "solution.en.md")
    assert re.search(r"items\s*=\s*None", solution), "solution 07 must show `items=None`"
    low = solution.lower()
    assert "default" in low and "mutable" in low, "solution 07 must explain the shared default list"
    assert "items=[]" in solution.replace(" ", ""), "solution 07 must show the naive `items=[]`"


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


def test_check_scripts_run_python_as_student_bounded_and_capped_inside_the_pipe():
    for task_id in SCRIPT_TASKS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "python3" in code, f"check.sh of {task_id} never runs python3"
        assert re.search(r"\bsu\b|\bsetpriv\b|\bsetuidgid\b|\brunuser\b", code), (
            f"check.sh of {task_id} must run the student's code as student"
        )
        assert "timeout" in code, f"check.sh of {task_id} must bound the student's code"
        assert "head -c" in code, (
            f"check.sh of {task_id} must cap the output inside the producing process (head -c)"
        )


def test_student_text_in_hints_goes_through_printf_s():
    for task_id in SCRIPT_TASKS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "printf '%s'" in code or 'printf "%s"' in code, (
            f"check.sh of {task_id} never uses printf '%s' for student-derived text"
        )


# ---------------------------------------------------------------- non-docker: the quiz


def test_tuple_quiz_is_about_item_assignment_and_one_option_is_right():
    task = _task("06-tuple-quiz")
    q = task.question["en"]
    assert "t = (1, 2, 3)" in q and "t[0] = 9" in q, "the quiz must show `t = (1, 2, 3)` and `t[0] = 9`"
    names = [i for i, o in enumerate(task.options) if re.search(r"\bTypeError\b", o["en"])]
    assert names == [task.correct], f"only the correct option names TypeError; got {names}"
    assert re.search(r"\bTypeError\b", task.options[task.correct]["he"]), "he keeps TypeError in English"
    wrong = [o["en"] for i, o in enumerate(task.options) if i != task.correct]
    assert any("(9, 2, 3)" in o for o in wrong), "a distractor says t becomes (9, 2, 3)"
    assert any(re.search(r"nothing|ignored|unchanged", o, re.I) for o in wrong), (
        "a distractor says that nothing happens"
    )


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


def _write_script(name: str, body: str) -> str:
    assert "EOS_684" not in body
    return f"cat > ~/{name} <<'EOS_684'\n{body}\nEOS_684\n"


def _put(machine: str, path: str, content: str):
    b64 = base64.b64encode(content.encode()).decode()
    r = _student(machine, f"mkdir -p {EX} && echo {b64} | base64 -d > {path}")
    assert r.returncode == 0, r.stderr


def _run(machine: str, command: str):
    """Run a command line as student in its home; returns (stdout without trailing blanks, exit code)."""
    res = _student(machine, f"cd ~ && {command}")
    return res.stdout.rstrip(), res.returncode


def _task_of(script: str) -> str:
    return next(t for t, s in SCRIPT_TASKS.items() if s == script)


def _near_miss(machine, script, body, why):
    """Fresh state of the task, then a plausible wrong file: the check must refuse it."""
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


REFERENCE = {
    "wordcount.py": (
        "import sys\nfrom collections import Counter\n"
        "words = open(sys.argv[1]).read().split()\nprint(Counter(words).most_common(1)[0][0])"
    ),
    "dedupe.py": "import sys\nprint(' '.join(dict.fromkeys(sys.argv[1:])))",
    "common.py": (
        "import sys\n"
        "def names(path):\n    return {l.strip() for l in open(path) if l.strip()}\n"
        "for n in sorted(names(sys.argv[1]) & names(sys.argv[2])):\n    print(n)"
    ),
    "scores.py": (
        "import sys\n"
        "pairs = []\nfor a in sys.argv[1:]:\n    name, score = a.rsplit(':', 1)\n    pairs.append((name, int(score)))\n"
        "pairs.sort(key=lambda p: p[1], reverse=True)\n"
        "for name, score in pairs:\n    print(name, score)"
    ),
    "merge.py": (
        "import sys\n"
        "def parse(s):\n    return dict(kv.split('=', 1) for kv in s.split(',') if kv)\n"
        "merged = {**parse(sys.argv[1]), **parse(sys.argv[2])}\n"
        "print(','.join(f'{k}={v}' for k, v in merged.items()))"
    ),
    "basket.py": (
        "def add_item(item, items=None):\n    if items is None:\n        items = []\n"
        "    items.append(item)\n    return items"
    ),
}

DRIVER = (
    "import json, basket\n"
    "out = [basket.add_item('a'), basket.add_item('b'), basket.add_item('c', ['x']),\n"
    "       basket.add_item('d'), basket.add_item('e', items=['y']), basket.add_item('f')]\n"
    "print(json.dumps(out))"
)
DRIVER_WANT = '[["a"], ["b"], ["x", "c"], ["d"], ["y", "e"], ["f"]]'


def _cases(machine: str, script: str) -> list[tuple[str, str]]:
    """(command, expected stdout) for the script, on inputs that are in no task text."""
    cases: list[tuple[str, str]] = []
    if script == "wordcount.py":
        for i, text in enumerate(WORD_FILES):
            _put(machine, f"{EX}/w{i}.txt", text)
            cases.append((f"python3 {script} {EX}/w{i}.txt", ref_wordcount(text)))
        mine = _student(machine, "cat ~/text.txt").stdout
        cases.append((f"python3 {script} text.txt", ref_wordcount(mine)))
    elif script == "common.py":
        for i, (a, b) in enumerate(COMMON_PAIRS):
            _put(machine, f"{EX}/a{i}.txt", a)
            _put(machine, f"{EX}/b{i}.txt", b)
            cases.append((f"python3 {script} {EX}/a{i}.txt {EX}/b{i}.txt", ref_common(a, b)))
        a = _student(machine, "cat ~/a.txt").stdout
        b = _student(machine, "cat ~/b.txt").stdout
        cases.append((f"python3 {script} a.txt b.txt", ref_common(a, b)))
    elif script == "dedupe.py":
        cases = [(f"python3 {script} {shlex.join(a)}", ref_dedupe(a)) for a in DEDUPE_ARGS]
    elif script == "scores.py":
        cases = [(f"python3 {script} {shlex.join(a)}", ref_scores(a)) for a in SCORES_ARGS]
    elif script == "merge.py":
        cases = [(f"python3 {script} {shlex.join(a)}", ref_merge(a)) for a in MERGE_ARGS]
    return cases


def _expect(machine: str, script: str):
    for cmd, want in _cases(machine, script):
        assert _run(machine, cmd) == (want.rstrip(), 0), (cmd, want)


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
def test_setup_run_again_after_the_solution_restores_the_starting_state(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _setup(machine, task_id)  # Restart task / Next: setup on the student's current machine
    _assert_failing_with_hints(machine, task_id, "after setup re-ran over a solved task")
    _, rc = _run(machine, f"test -e ~/{SCRIPT_TASKS[task_id]}")
    assert rc != 0, f"setup of {task_id} left the student's ~/{SCRIPT_TASKS[task_id]} in place"


@pytest.mark.docker
def test_setup_writes_the_data_files_the_student_can_read(machine):
    _setup(machine, "01-word-count")
    text = _student(machine, "cat ~/text.txt")
    assert text.returncode == 0, "setup must leave a readable ~/text.txt"
    words = text.stdout.split()
    assert len(words) >= 30
    assert all(re.fullmatch(r"[a-z]+", w) for w in words), "text.txt holds lowercase words only"
    top = Counter(words).most_common(2)
    assert top[0][1] > top[1][1], "the most common word of text.txt must be unique"
    _setup(machine, "03-common-names")
    a = _student(machine, "cat ~/a.txt")
    b = _student(machine, "cat ~/b.txt")
    assert a.returncode == 0 and b.returncode == 0, "setup must leave readable ~/a.txt and ~/b.txt"
    na, nb = _names(a.stdout), _names(b.stdout)
    assert len(na) >= 5 and len(nb) >= 5
    assert len(na & nb) >= 2 and na != nb and not na <= nb and not nb <= na
    for name in na | nb:
        assert re.fullmatch(r"[A-Za-z]+", name), f"fake first names only: {name!r}"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_python_file_needs_no_executable_bit(machine, task_id, script):
    _setup(machine, task_id)
    _solve(machine, task_id)
    r = _student(machine, f"chmod 644 ~/{script}")
    assert r.returncode == 0
    _assert_passing(machine, task_id, "the solution without an x bit")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_missing_file_and_a_broken_file_fail_with_hints(machine, task_id, script):
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "with no file")
    for why, body in {
        "a syntax error": "print('oops'",
        "a traceback": "raise SystemExit(3)",
        "an empty file": "",
    }.items():
        _student(machine, _write_script(script, body))
        _assert_failing_with_hints(machine, task_id, f"for {why}")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_the_check_runs_the_code_and_never_as_root(machine, task_id, script):
    _setup(machine, task_id)
    _solve(machine, task_id)
    probe = 'import os; open("/tmp/who-ran-684", "a").write(str(os.getuid()) + chr(10))'
    r = _student(machine, f"rm -f /tmp/who-ran-684; sed -i '1i {probe}' ~/{script}")
    assert r.returncode == 0
    _assert_passing(machine, task_id, "the solution with an id probe")
    who = _student(machine, "cat /tmp/who-ran-684").stdout.split()
    assert who, f"the check of {task_id} never ran ~/{script}"
    assert "0" not in who, f"the check of {task_id} ran the student's code as root: {who}"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_file_that_sleeps_forever_does_not_hang_the_check(machine, task_id, script):
    _setup(machine, task_id)
    _solve(machine, task_id)
    r = _student(machine, f"sed -i '1i import time; time.sleep(600)' ~/{script}")
    assert r.returncode == 0
    _assert_failing_with_hints(machine, task_id, "for code that sleeps 600 s")  # < 20 s inside


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_file_that_prints_endlessly_ends_with_a_fail_not_a_hang(machine, task_id, script):
    """Output is capped inside the producing process, before `$(...)` could collect it."""
    _setup(machine, task_id)
    _solve(machine, task_id)
    r = _student(machine, f"sed -i \"1i while True: print('x')\" ~/{script}")
    assert r.returncode == 0
    res, _ = _assert_failing_with_hints(machine, task_id, "for code that prints endlessly first")
    assert len(res.stdout) < 20000, "the check echoed a runaway output"
    _setup(machine, task_id)
    _solve(machine, task_id)
    r = _student(machine, f"printf '%s\\n' \"while True: print('x' * 1000)\" >> ~/{script}")
    assert r.returncode == 0
    res, _ = _assert_failing_with_hints(machine, task_id, "for code that prints endlessly after the answer")
    assert len(res.stdout) < 20000, "the check echoed a runaway output"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_file_that_prints_the_protocol_lines_itself_does_not_pass(machine, task_id, script):
    body = "for i in range(1, 12):\n    print('PASS', i)\nprint('FAIL 1 fake')"
    _setup(machine, task_id)
    _student(machine, _write_script(script, body))
    _assert_failing_with_hints(machine, task_id, "for code that echoes PASS lines")
    _setup(machine, task_id)
    _student(machine, _write_script(script, REFERENCE[script] + "\n" + body))
    _assert_failing_with_hints(machine, task_id, "for the answer plus echoed PASS lines")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_student_text_in_hints_is_not_executed_or_parsed(machine, task_id, script):
    body = (
        "import sys\n"
        "print('`touch /tmp/pwned-684` $(touch /tmp/pwned-684) %s %n \\\\n \"; touch /tmp/pwned-684 #')\n"
        "print('\\nPASS 1\\nPASS 2\\nFAIL 9 x')\n"
        "print('$(touch /tmp/pwned-684)', file=sys.stderr)\n"
        "def add_item(item, items=None):\n    return ['`touch /tmp/pwned-684`', '$(touch /tmp/pwned-684)', '\\nPASS 1']\n"
    )
    _setup(machine, task_id)
    _student(machine, "rm -f /tmp/pwned-684")
    _student(machine, _write_script(script, body))
    _assert_failing_with_hints(machine, task_id, "for hostile output")
    assert _student(machine, "test -e /tmp/pwned-684").returncode != 0, "student text was executed"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_symlink_to_a_root_file_leaks_nothing_and_fails(machine, task_id, script):
    _setup(machine, task_id)
    r = _student(machine, f"ln -sf /etc/shadow ~/{script}")
    assert r.returncode == 0
    res, _ = _assert_failing_with_hints(machine, task_id, "for a symlink to /etc/shadow")
    assert "root:" not in res.stdout, "the check printed a root-only file"


@pytest.mark.docker
def test_the_check_leaves_the_student_home_and_the_files_unchanged(machine):
    """Hidden inputs must not litter the student's home or rewrite the student's work."""
    for task_id in SCRIPT_TASKS:
        _setup(machine, task_id)
        _solve(machine, task_id)
        listing = "cd ~ && find . -xdev -type f -not -name '*.pyc' | sort | xargs -d '\\n' sha256sum"
        before = _student(machine, listing).stdout
        _assert_passing(machine, task_id, "the solution")
        after = _student(machine, listing).stdout
        assert before == after, f"the check of {task_id} changed the student's home folder"


# ---------------------------------------------------------------- docker: the solutions behave


@pytest.mark.docker
@pytest.mark.parametrize("script", ["wordcount.py", "dedupe.py", "common.py", "scores.py", "merge.py"])
def test_solution_scripts_do_what_the_issue_says_on_inputs_of_the_exam(machine, script):
    task_id = _task_of(script)
    _setup(machine, task_id)
    _solve(machine, task_id)
    _expect(machine, script)


@pytest.mark.docker
def test_solution_basket_gives_independent_lists(machine):
    _setup(machine, "07-default-trap")
    _solve(machine, "07-default-trap")
    assert _run(machine, f'python3 -c "{DRIVER}"') == (DRIVER_WANT, 0)


# ---------------------------------------------------------------- docker: the reference implementations pass


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "script"), sorted(SCRIPT_TASKS.items()))
def test_a_plain_reference_implementation_passes(machine, task_id, script):
    _alternative(machine, script, REFERENCE[script], "a plain implementation")


# ---------------------------------------------------------------- docker: hard-coded answers fail


@pytest.mark.docker
def test_wordcount_hard_coded_answers_fail(machine):
    _setup(machine, "01-word-count")
    mine = ref_wordcount(_student(machine, "cat ~/text.txt").stdout)
    for why, body in {
        "prints the winner of the visible text.txt": f"print({mine!r})",
        "reads ~/text.txt whatever the argument": (
            "from collections import Counter\n"
            "print(Counter(open('/home/student/text.txt').read().split()).most_common(1)[0][0])"
        ),
        "always prints the": "print('the')",
    }.items():
        _student(machine, _write_script("wordcount.py", body))
        _assert_failing_with_hints(machine, "01-word-count", f"for code that {why}")


@pytest.mark.docker
def test_wordcount_near_misses_fail(machine):
    head = "import sys\nfrom collections import Counter\nw = open(sys.argv[1]).read().split()\nc = Counter(w)\n"
    for why, body in {
        "prints the count": head + "print(c.most_common(1)[0][1])",
        "prints the word and the count": head + "print(*c.most_common(1)[0])",
        "prints the least common": head + "print(min(c, key=c.get))",
        "prints the first word": head + "print(w[0])",
        "prints the alphabetically last": head + "print(sorted(c)[-1])",
        "prints the longest word": head + "print(max(c, key=len))",
        "prints a list": head + "print(c.most_common(1))",
        "counts the first line only": (
            "import sys\nfrom collections import Counter\n"
            "w = open(sys.argv[1]).readline().split()\nprint(Counter(w).most_common(1)[0][0])"
        ),
        "counts letters": head + "print(Counter(''.join(w)).most_common(1)[0][0])",
    }.items():
        _near_miss(machine, "wordcount.py", body, why)


@pytest.mark.docker
def test_wordcount_alternative_implementations_pass(machine):
    _alternative(
        machine, "wordcount.py",
        "import sys\ncounts = {}\nfor line in open(sys.argv[1]):\n    for w in line.split():\n"
        "        counts[w] = counts.get(w, 0) + 1\nprint(max(counts, key=counts.get))",
        "a hand-written dict",
    )
    _alternative(
        machine, "wordcount.py",
        "import sys\nwords = open(sys.argv[1]).read().split()\nprint(max(set(words), key=words.count), end='')",
        "max over set with count, no trailing newline",
    )
    _alternative(
        machine, "wordcount.py",
        "import sys\nfrom collections import defaultdict\nd = defaultdict(int)\n"
        "with open(sys.argv[1]) as f:\n    for w in f.read().split():\n        d[w] += 1\n"
        "print(sorted(d, key=d.get)[-1])",
        "a defaultdict and sorted",
    )


@pytest.mark.docker
def test_dedupe_hard_coded_and_near_miss_scripts_fail(machine):
    _setup(machine, "02-dedupe")
    shown = _examples("02-dedupe", "dedupe.py") + [["pear", "apple", "pear", "fig", "apple"]]
    cheats = {"always prints one word": "print('x')"}
    for n, args in enumerate(shown):
        cheats[f"knows the example {n}"] = (
            f"import sys\nif sys.argv[1:] == {args!r}:\n    print({ref_dedupe(args)!r})\nelse:\n    print('x')"
        )
    cheats.update({
        "sorts the unique words": "import sys\nprint(' '.join(sorted(set(sys.argv[1:]))))",
        "reverse sorted": "import sys\nprint(' '.join(sorted(set(sys.argv[1:]), reverse=True)))",
        "keeps the last occurrence": (
            "import sys\na = sys.argv[1:]\nprint(' '.join(w for i, w in enumerate(a) if w not in a[i + 1:]))"
        ),
        "prints the duplicates only": (
            "import sys\nfrom collections import Counter\nc = Counter(sys.argv[1:])\n"
            "print(' '.join(w for w in c if c[w] > 1))"
        ),
        "prints the original list": "import sys\nprint(' '.join(sys.argv[1:]))",
        "joins with commas": "import sys\nprint(','.join(dict.fromkeys(sys.argv[1:])))",
        "prints a python list": "import sys\nprint(list(dict.fromkeys(sys.argv[1:])))",
        "one word per line": "import sys\nprint(*dict.fromkeys(sys.argv[1:]), sep='\\n')",
        "removes only the first duplicate": (
            "import sys\na = sys.argv[1:]\nfor w in a:\n    if a.count(w) > 1:\n        a.remove(w)\n        break\nprint(' '.join(a))"
        ),
    })
    for why, body in cheats.items():
        _student(machine, _write_script("dedupe.py", body))
        _assert_failing_with_hints(machine, "02-dedupe", f"for code that {why}")


@pytest.mark.docker
def test_dedupe_alternative_implementations_pass(machine):
    _alternative(
        machine, "dedupe.py",
        "import sys\nseen = set()\nout = []\nfor w in sys.argv[1:]:\n    if w not in seen:\n"
        "        seen.add(w)\n        out.append(w)\nprint(' '.join(out))",
        "a seen set and a loop",
    )
    _alternative(
        machine, "dedupe.py",
        "import sys\nout = []\nfor w in sys.argv[1:]:\n    if w not in out:\n        out.append(w)\n"
        "print(*out)",
        "a list membership test and print(*out)",
    )
    _alternative(
        machine, "dedupe.py",
        "import sys\nsys.stdout.write(' '.join(list(dict.fromkeys(sys.argv[1:]))))",
        "dict.fromkeys without a newline",
    )


@pytest.mark.docker
def test_common_hard_coded_and_near_miss_scripts_fail(machine):
    _setup(machine, "03-common-names")
    a = _student(machine, "cat ~/a.txt").stdout
    b = _student(machine, "cat ~/b.txt").stdout
    head = (
        "import sys\n"
        "def names(p):\n    return {l.strip() for l in open(p) if l.strip()}\n"
        "a, b = names(sys.argv[1]), names(sys.argv[2])\n"
    )
    for why, body in {
        "prints the answer for the visible files": f"print({ref_common(a, b)!r})",
        "reads a.txt and b.txt whatever the arguments": (
            "def names(p):\n    return {l.strip() for l in open(p) if l.strip()}\n"
            "for n in sorted(names('/home/student/a.txt') & names('/home/student/b.txt')):\n    print(n)"
        ),
        "prints the union": head + "print(*sorted(a | b), sep='\\n')",
        "prints the symmetric difference": head + "print(*sorted(a ^ b), sep='\\n')",
        "prints the names only in a": head + "print(*sorted(a - b), sep='\\n')",
        "sorts backwards": head + "print(*sorted(a & b, reverse=True), sep='\\n')",
        "prints one comma separated line": head + "print(','.join(sorted(a & b)))",
        "prints the count": head + "print(len(a & b))",
        "keeps the duplicates": (
            "import sys\nb = {l.strip() for l in open(sys.argv[2])}\n"
            "for l in open(sys.argv[1]):\n    if l.strip() in b and l.strip():\n        print(l.strip())"
        ),
        "ignores case": (
            "import sys\n"
            "def names(p):\n    return {l.strip().lower() for l in open(p) if l.strip()}\n"
            "print(*sorted(names(sys.argv[1]) & names(sys.argv[2])), sep='\\n')"
        ),
        "counts the blank line as a name": (
            "import sys\n"
            "a = set(open(sys.argv[1]).read().split('\\n'))\nb = set(open(sys.argv[2]).read().split('\\n'))\n"
            "print(*sorted(a & b), sep='\\n')"
        ),
    }.items():
        _near_miss(machine, "common.py", body, why)


@pytest.mark.docker
def test_common_alternative_implementations_pass(machine):
    _alternative(
        machine, "common.py",
        "import sys\na = set(open(sys.argv[1]).read().split())\nb = set(open(sys.argv[2]).read().split())\n"
        "print('\\n'.join(sorted(a.intersection(b))))",
        "split(), intersection and a joined print (a blank line when empty)",
    )
    _alternative(
        machine, "common.py",
        "import sys\na = {l.strip() for l in open(sys.argv[1])} - {''}\n"
        "b = {l.strip() for l in open(sys.argv[2])} - {''}\n"
        "result = sorted(a & b)\nfor name in result:\n    print(name)",
        "a set difference to drop the blank",
    )


@pytest.mark.docker
def test_scores_hard_coded_and_near_miss_scripts_fail(machine):
    _setup(machine, "04-sort-scores")
    shown = _examples("04-sort-scores", "scores.py") + [["dana:70", "omer:95", "noa:80"]]
    cheats = {"always prints one line": "print('x 1')"}
    for n, args in enumerate(shown):
        cheats[f"knows the example {n}"] = (
            f"import sys\nif sys.argv[1:] == {args!r}:\n    print({ref_scores(args)!r})\nelse:\n    print('x 1')"
        )
    head = "import sys\np = [(a.rsplit(':', 1)[0], a.rsplit(':', 1)[1]) for a in sys.argv[1:]]\n"
    cheats.update({
        "sorts ascending": head + "for n, s in sorted(p, key=lambda t: int(t[1])):\n    print(n, s)",
        "sorts the scores as text": head + "for n, s in sorted(p, key=lambda t: t[1], reverse=True):\n    print(n, s)",
        "sorts by name": head + "for n, s in sorted(p):\n    print(n, s)",
        "prints the names only": head + "for n, s in sorted(p, key=lambda t: -int(t[1])):\n    print(n)",
        "prints name:score": head + "for n, s in sorted(p, key=lambda t: -int(t[1])):\n    print(n + ':' + s)",
        "prints tuples": head + "for n, s in sorted(p, key=lambda t: -int(t[1])):\n    print((n, int(s)))",
        "prints the score first": head + "for n, s in sorted(p, key=lambda t: -int(t[1])):\n    print(s, n)",
        "prints on one line": head + "print(' '.join(f'{n} {s}' for n, s in sorted(p, key=lambda t: -int(t[1]))))",
        "prints floats": head + "for n, s in sorted(p, key=lambda t: -int(t[1])):\n    print(n, float(s))",
        "prints only the top three": head + "for n, s in sorted(p, key=lambda t: -int(t[1]))[:3]:\n    print(n, s)",
        "loses the first pair": head + "for n, s in sorted(p[1:], key=lambda t: -int(t[1])):\n    print(n, s)",
    })
    for why, body in cheats.items():
        _student(machine, _write_script("scores.py", body))
        _assert_failing_with_hints(machine, "04-sort-scores", f"for code that {why}")


@pytest.mark.docker
def test_scores_alternative_implementations_pass(machine):
    _alternative(
        machine, "scores.py",
        "import sys\nfrom operator import itemgetter\n"
        "pairs = [(a.split(':')[0], int(a.split(':')[1])) for a in sys.argv[1:]]\n"
        "for n, s in sorted(pairs, key=itemgetter(1), reverse=True):\n    print(f'{n} {s}')",
        "itemgetter and reverse=True",
    )
    _alternative(
        machine, "scores.py",
        "import sys\npairs = []\nfor a in sys.argv[1:]:\n    n, s = a.split(':')\n    pairs.append((n, int(s)))\n"
        "pairs.sort(key=lambda t: -t[1])\nfor t in pairs:\n    print(*t)",
        "sort with a negated key and print(*t)",
    )
    _alternative(
        machine, "scores.py",
        "import sys\npairs = [(int(a.split(':')[1]), a.split(':')[0]) for a in sys.argv[1:]]\n"
        "pairs.sort()\npairs.reverse()\nprint('\\n'.join(f'{n} {s}' for s, n in pairs))",
        "swapped tuples, sort and reverse",
    )


@pytest.mark.docker
def test_merge_hard_coded_and_near_miss_scripts_fail(machine):
    _setup(machine, "05-merge-dicts")
    shown = _examples("05-merge-dicts", "merge.py") + [["a=1,b=2", "b=3,c=4"]]
    cheats = {"always prints one pair": "print('a=1')"}
    for n, args in enumerate(shown):
        if len(args) != 2:
            continue
        cheats[f"knows the example {n}"] = (
            f"import sys\nif sys.argv[1:] == {args!r}:\n    print({ref_merge(args)!r})\nelse:\n    print('a=1')"
        )
    head = (
        "import sys\n"
        "def parse(s):\n    return dict(kv.split('=', 1) for kv in s.split(',') if kv)\n"
        "a, b = parse(sys.argv[1]), parse(sys.argv[2])\n"
        "def show(d):\n    print(','.join(f'{k}={v}' for k, v in d.items()))\n"
    )
    cheats.update({
        "lets the first dict win": head + "show({**b, **a})",
        "ignores the second dict": head + "show(a)",
        "ignores the first dict": head + "show(b)",
        "sorts the keys": head + "show(dict(sorted({**a, **b}.items())))",
        "keeps the keys of the second dict first": head + "show({**b, **{k: v for k, v in a.items() if k not in b}})",
        "joins the values of shared keys": (
            head + "show({k: a.get(k, '') + b.get(k, '') for k in {**a, **b}})"
        ),
        "separates with semicolons": head + "print(';'.join(f'{k}={v}' for k, v in {**a, **b}.items()))",
        "prints a python dict": head + "print({**a, **b})",
        "prints only the keys": head + "print(','.join({**a, **b}))",
        "one pair per line": head + "print(*(f'{k}={v}' for k, v in {**a, **b}.items()), sep='\\n')",
    })
    for why, body in cheats.items():
        _student(machine, _write_script("merge.py", body))
        _assert_failing_with_hints(machine, "05-merge-dicts", f"for code that {why}")


@pytest.mark.docker
def test_merge_alternative_implementations_pass(machine):
    parse = "def parse(s):\n    return dict(kv.split('=', 1) for kv in s.split(',') if kv)\n"
    show = "print(','.join(f'{k}={v}' for k, v in m.items()))"
    for why, merge in {
        "a | b": "m = a | b",
        "dict(a, **b)": "m = dict(a, **b)",
        "{**a, **b}": "m = {**a, **b}",
        "copy and update": "m = a.copy()\nm.update(b)",
        "a loop": "m = dict(a)\nfor k in b:\n    m[k] = b[k]",
    }.items():
        _alternative(
            machine, "merge.py",
            f"import sys\n{parse}a, b = parse(sys.argv[1]), parse(sys.argv[2])\n{merge}\n{show}",
            why,
        )


# ---------------------------------------------------------------- docker: the trap


@pytest.mark.docker
def test_the_trap_naive_default_list_fails_with_a_hint_naming_the_default(machine):
    naive = "def add_item(item, items=[]):\n    items.append(item)\n    return items"
    res, parsed = _near_miss(machine, "basket.py", naive, "the naive default list `items=[]`")
    hints = " ".join(it.hint or "" for it in parsed.items.values() if not it.passed).lower()
    assert "default" in hints, f"the hint must name the default argument:\n{res.stdout}"
    assert "shared" in hints or "same list" in hints or "one list" in hints or "between calls" in hints, (
        f"the hint should say that the list is shared between calls:\n{res.stdout}"
    )
    # the trap is real: the naive module really returns shared lists (python itself shows it)
    _student(machine, _write_script("basket.py", naive))
    out, rc = _run(machine, "python3 -c \"import basket; basket.add_item('a'); print(basket.add_item('b'))\"")
    assert (out, rc) == ("['a', 'b']", 0)


@pytest.mark.docker
def test_the_fixed_answer_passes_and_gives_independent_lists(machine):
    _alternative(machine, "basket.py", REFERENCE["basket.py"], "the `items=None` answer")
    out, rc = _run(machine, "python3 -c \"import basket; basket.add_item('a'); print(basket.add_item('b'))\"")
    assert (out, rc) == ("['b']", 0)


@pytest.mark.docker
def test_basket_near_misses_fail(machine):
    for why, body in {
        "keeps the items in a module level list": (
            "_all = []\ndef add_item(item, items=None):\n    _all.append(item)\n    return _all"
        ),
        "returns nothing": (
            "def add_item(item, items=None):\n    if items is None:\n        items = []\n    items.append(item)"
        ),
        "has another name": (
            "def add(item, items=None):\n    if items is None:\n        items = []\n    items.append(item)\n    return items"
        ),
        "returns the item": "def add_item(item, items=None):\n    return item",
        "prints instead of returning": (
            "def add_item(item, items=None):\n    if items is None:\n        items = []\n"
            "    items.append(item)\n    print(items)"
        ),
        "ignores the list it is given": "def add_item(item, items=None):\n    return [item]",
        "never creates the list": "def add_item(item, items=None):\n    items.append(item)\n    return items",
        "puts the item first": (
            "def add_item(item, items=None):\n    if items is None:\n        items = []\n    return [item] + items"
        ),
        "returns a tuple": (
            "def add_item(item, items=None):\n    if items is None:\n        items = []\n    return tuple(items + [item])"
        ),
        "has a fixed answer for the example": (
            "def add_item(item, items=None):\n    return ['a'] if item == 'a' else ['b']"
        ),
        "shares a list through a keyword only default": (
            "def add_item(item, *, items=[]):\n    items.append(item)\n    return items"
        ),
    }.items():
        _near_miss(machine, "basket.py", body, why)


@pytest.mark.docker
def test_basket_equally_correct_alternatives_pass(machine):
    for why, body in {
        "a copy of the default list": (
            "def add_item(item, items=[]):\n    items = list(items)\n    items.append(item)\n    return items"
        ),
        "a tuple default": "def add_item(item, items=()):\n    return list(items) + [item]",
        "a conditional expression and +": (
            "def add_item(item, items=None):\n    items = [] if items is None else items\n    return items + [item]"
        ),
        "a copy of the given list": (
            "def add_item(item, items=None):\n    base = [] if items is None else list(items)\n"
            "    base.append(item)\n    return base"
        ),
        "chatter at import time": (
            "print('basket loaded')\n"
            "def add_item(item, items=None):\n    if items is None:\n        items = []\n"
            "    items.append(item)\n    return items"
        ),
        "a docstring, type hints and a main guard": (
            "from typing import Optional\n\n\n"
            "def add_item(item: str, items: Optional[list] = None) -> list:\n    '''Add an item.'''\n"
            "    if items is None:\n        items = []\n    items.append(item)\n    return items\n\n\n"
            "if __name__ == '__main__':\n    print(add_item('demo'))"
        ),
    }.items():
        _alternative(machine, "basket.py", body, why)
