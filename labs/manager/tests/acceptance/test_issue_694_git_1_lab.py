"""Acceptance tests for issue #694: lab content "Git 1: commits, history and branches" (en + he), lesson 34 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/git/git-1/lab.yaml   course dir `git`, lab id `git-1` (the validator requires
    id == directory name). module: 4, lesson: 34 (D191 v2 numbering), image: term, sudo: false
    (explicit key), status: published, no internet, time_limit_min 45, six tasks.

Tasks (ids and order are fixed; kind in brackets). All repositories are in ~/project
(/home/student/project), student is the only user, and every hands-on setup.sh rebuilds ~/project
and the task's answer file from scratch (self-contained: it never relies on an earlier task).
setup.sh runs as root with only SETUID/SETGID (no CHOWN, DAC_OVERRIDE or FOWNER), so it cannot chown:
every file setup makes in the home folder must be owned by `student` (made through `su student -s
/bin/sh -c ...`); root-only records live outside the home (e.g. /var/lib/lf-git1, mode 0700). Setup also removes
~/.gitconfig and ~/.config/git so a global identity cannot mask a task.

  01-init-commit  [hands-on]  Setup: ~/project holds only README.md (`# Demo project`), no .git.
        The student runs git init in ~/project, sets `user.name` = `Lab Student` and `user.email` =
        `student@example.com` in the repository's LOCAL config, and commits README.md with the
        message `Add README`. The branch name is free (main or master).
        Check, state only: ~/project/.git is a real repository; `git config --local user.name` and
        `user.email` have these values; some commit in HEAD's history has the subject exactly
        `Add README` (a body after the subject is fine) and README.md in its tree; the author of
        that commit is Lab Student <student@example.com>. A global identity alone fails the local
        items; an empty commit with the right message fails the tree item.

  02-gitignore-trap  [hands-on]  Setup: a repository on branch `main` with one commit
        `Add README` (README.md plus app.py) and the local identity above already set; an untracked
        `app.log` (random content) that is STAGED (git add app.log, not committed), and no
        .gitignore. The student adds a .gitignore for `*.log`, so app.log is not tracked, and commits
        the result with the message `Ignore log files`.
        THE TRAP (D191): .gitignore does not untrack a file that is already staged. Committing
        .gitignore with `git add .gitignore && git commit` also commits app.log. The task text does
        not say `git rm --cached` or `untrack`; solution.en.md shows `git rm --cached app.log` and
        explains the index / staged versus ignored. The hints lead to "staged"/"index"/"tracked".
        Check, state only: ~/project/.gitignore makes git ignore `app.log` AND a probe file the
        check invents (`debug.log`, via `git check-ignore`) and does not ignore README.md; app.log is
        not in the index and not in HEAD's tree; app.log still exists in the working tree with the
        content setup wrote (plain `rm` fails); HEAD's subject is `Ignore log files` and HEAD's tree
        has .gitignore. Fixing a wrong first commit with `git rm --cached app.log` and
        `git commit --amend -m 'Ignore log files'` passes.

  03-find-commit  [hands-on]  Setup: a repository on branch `main` with this history (oldest first):
        `Add README`, `Add app.py`, `Draft config.yml layout` (adds docs/notes.md, NOT config.yml),
        `Add service settings` (ADDS config.yml, and nothing else; this is the answer), `Update config.yml timeouts`
        (modifies config.yml), `Add tests`. Author and commit dates and the file contents carry random
        values (and the identity is Lab Student), so the hashes differ every setup run. The student
        writes the short hash of the commit that ADDED config.yml to ~/config-commit.txt (the task
        text does not give the message `Add service settings`, so grepping the log for "config"
        finds only the decoys).
        Check: the file holds exactly one whitespace-trimmed token, lowercase hex of 7 to 40
        characters, that resolves (a prefix) to the commit setup recorded as the adder of config.yml.
        The record is kept where the student cannot change it (root-only), so rewriting history
        cannot move the answer; a hash from another run, a decoy's hash, HEAD's hash, 5 characters,
        extra words or an empty file fail.

  04-diff-line  [hands-on]  Setup: a repository on branch `main` with settings.conf (8 lines of
        `key=value`) committed, then ONE line of it changed in the working tree (not staged, not
        committed); old and new text carry random numbers, so they differ every setup run. The
        student uses git diff and writes the NEW line (the one that starts with `+` in the diff,
        without the `+`) to ~/changed-line.txt.
        Check: the file, trimmed of surrounding whitespace, is exactly that line (the old line, the
        whole diff, the `+` prefix, or another line fail); settings.conf still carries the
        uncommitted change (the student must not commit or revert it). The expected line is taken
        from setup's root-only record or from the repository in the safe way described below.

  05-branch-merge  [hands-on]  Setup: a repository on branch `main` with `Add README` and
        `Add app.py` commits, clean working tree, local identity set. The student creates branch
        `feature`, adds login.py there and commits with the message `Add login`, then merges
        `feature` into `main`.
        Check, state only: branch `feature` exists; a commit with subject exactly `Add login` that
        adds login.py is reachable from `feature` AND from `main`; main's tree has login.py; main
        still has the two setup commits in its history. A fast-forward merge, `--no-ff` and a real
        merge commit (main moved on first) are all accepted (decision: the lesson is about getting
        the work into main, so the check looks at reachability, not at the merge style). A commit
        not merged, the wrong branch name, the wrong message, and refs written by hand to point at
        main's tip (no real commit) fail.

  06-head-quiz  [quiz]  what `HEAD` is. `question` and `options` in en and he (Latin technical
        terms inside Hebrew text), `correct` an int index. The correct option is the only one that
        says `current` and `commit` and names a pointer (or reference); one distractor says the
        first commit, one says the remote server; the he options keep `HEAD` in Latin.

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md, setup.sh, check.sh and the exam-only `solution.sh` (the commands that solve
    the task, run as `student` through a login shell; the loader ignores it). All .sh files: LF
    endings, a `#!/bin/sh` or `#!/bin/bash` shebang, mode 0755 in git. The task texts show the exact
    names and values above in code spans, in both languages.

check.sh protocol (spec section 7, asserted exactly): runs as root, finishes in under 20 s, prints
    `PASS <n>` or `FAIL <n> <hint>` per checklist item (N >= 2), exit 0 only when all pass, every
    FAIL line has a non-empty hint of at most 300 characters. A check leaves the student's home
    byte for byte unchanged (use GIT_OPTIONAL_LOCKS=0 / --no-optional-locks so git does not
    rewrite the index). setup.sh: run as root, exit 0, idempotent; after the solution a second run
    brings the task back to failing and removes the task's answer file and student work.

Checks never run student-controlled git configuration as root (the repository is the student's: a
    hostile .git/config, hook, .git/info/attributes or filter must not run). Either every git call
    in check.sh disables the vectors (`-c core.fsmonitor= -c core.hooksPath=/dev/null` and friends,
    `GIT_CONFIG_NOSYSTEM`, no external diff and no textconv: e.g. `--no-ext-diff --no-textconv`), or
    git runs as `student` (su, runuser or setpriv). The exam proves it by behaviour: a marker file
    records the uid of every run of the hostile commands, and root (uid 0) must never appear. It also
    reads check.sh: it names either `core.fsmonitor` and `core.hooksPath`, or a drop to student. The
    repository belongs to student, so git as root also needs `safe.directory` (`-c
    safe.directory=*` or equivalent); the solved lab must pass as a plain student would run it.

No fixed hashes: no setup.sh or check.sh has a hex literal that looks like an abbreviated hash.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags of
app.runtime.container_spec (the #12 exam's `machine` fixture). They are parametrised over the fixed
task ids, so a missing lab fails them. Students and fixtures are fake; no real student data.
"""
# ruff: noqa: F811, E501
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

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
LAB_DIR = CONTENT_ROOT / "git" / "git-1"
LAB_ID = "git-1"
LAB_KEY = "git/git-1"

TASKS = [
    ("01-init-commit", "hands-on"),
    ("02-gitignore-trap", "hands-on"),
    ("03-find-commit", "hands-on"),
    ("04-diff-line", "hands-on"),
    ("05-branch-merge", "hands-on"),
    ("06-head-quiz", "quiz"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
T1, T2, T3, T4, T5, T6 = (t for t, _ in TASKS)
REPO_TASKS = [T2, T3, T4, T5]  # tasks that start with a repository set up by setup.sh

NAME = "Lab Student"
EMAIL = "student@example.com"
README_MSG = "Add README"
IGNORE_MSG = "Ignore log files"
ADDER_MSG = "Add service settings"
FEATURE_MSG = "Add login"
HOME = "/home/student"
PROJECT = f"{HOME}/project"
HASH_FILE = "~/config-commit.txt"
LINE_FILE = "~/changed-line.txt"
ANSWER_FILES = {T3: "config-commit.txt", T4: "changed-line.txt"}

# exact names and values that the en and he task texts show in code spans
TEXT_PINS = {
    T1: ["~/project", "README.md", "Add README", "user.name", "user.email", "Lab Student",
         "student@example.com"],
    T2: [".gitignore", "*.log", "app.log", "Ignore log files"],
    T3: ["config.yml", "~/config-commit.txt"],
    T4: ["settings.conf", "~/changed-line.txt"],
    T5: ["feature", "main", "login.py", "Add login"],
}
HEBREW = re.compile("[֐-׿]")
HASHLIKE = re.compile(r"(?<![0-9A-Za-z])(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}(?![0-9A-Za-z])")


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


def test_lab_is_module_4_lesson_34_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (4, 34)
    assert lab.image == "term"
    assert lab.path.name == LAB_ID
    assert lab.path.parent.name == "git"


def test_status_is_published():
    assert _lab().status == "published"
    assert _raw().get("status") == "published"


def test_sudo_is_false_explicitly_and_internet_is_off():
    raw = _raw()
    assert raw.get("sudo") is False, "lab.yaml must say `sudo: false`"
    assert _lab().sudo is False
    assert raw.get("internet") is False, "lab.yaml must say `internet: false`"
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


def test_solution_sh_uses_git_and_no_sudo_and_sets_identity_locally():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "solution.sh")
        assert "git" in code, f"{task_id}/solution.sh never runs git"
        assert "sudo" not in code
    one = _text(_task_dir(T1) / "solution.sh")
    assert "--global" not in one and "--system" not in one, "task 01 sets the identity locally"
    assert "user.name" in one and "user.email" in one and NAME in one and EMAIL in one


def test_the_trap_is_not_given_away_in_the_task_text_but_explained_in_the_solution():
    d = _task_dir(T2)
    for name in ("task.en.md", "task.he.md"):
        text = _text(d / name).lower()
        assert "--cached" not in text and "untrack" not in text and "git rm" not in text, (
            f"{name}: task 02 must not hint at git rm --cached"
        )
    solution = _text(d / "solution.en.md")
    assert "git rm --cached" in solution, "solution 02 must show `git rm --cached app.log`"
    assert re.search(r"index|staged|stage", solution, re.I), "solution 02 must explain the index"
    assert "Add service settings" not in _text(_task_dir(T3) / "task.en.md"), (
        "task 03 must not give the commit message away"
    )
    assert "Add service settings" not in _text(_task_dir(T3) / "task.he.md")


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


def test_setup_and_check_hold_no_fixed_hash():
    for task_id in HANDS_ON_IDS:
        for name in ("setup.sh", "check.sh"):
            text = _text(_task_dir(task_id) / name)
            found = HASHLIKE.findall(text)
            assert not found, f"{task_id}/{name} holds what looks like a commit hash: {found}"


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_runs_git_safely_or_as_student(task_id):
    code = _text(_task_dir(task_id) / "check.sh")
    assert "git" in code, f"check.sh of {task_id} never runs git"
    drops = re.search(r"\bsu\b|\bsetpriv\b|\brunuser\b|\bsetuidgid\b", code)
    safe = "core.fsmonitor" in code and "core.hooksPath" in code
    assert drops or safe, (
        f"check.sh of {task_id} runs git on the student's repository as root without "
        "`-c core.fsmonitor= -c core.hooksPath=...` (and it does not drop to student)"
    )
    assert "timeout" in code, f"check.sh of {task_id} must bound its git calls with timeout"


# ---------------------------------------------------------------- non-docker: the quiz


def test_head_quiz_is_about_head_and_one_option_is_right():
    task = _task(T6)
    assert "HEAD" in task.question["en"] and "HEAD" in task.question["he"]
    right = [
        i for i, o in enumerate(task.options)
        if re.search(r"\bcurrent\b", o["en"], re.I)
        and re.search(r"\bcommit\b", o["en"], re.I)
        and re.search(r"pointer|reference", o["en"], re.I)
    ]
    assert right == [task.correct], f"only the correct option names the current commit; got {right}"
    assert "HEAD" in task.options[task.correct]["he"] or "commit" in task.options[task.correct]["he"]
    wrong = [o["en"] for i, o in enumerate(task.options) if i != task.correct]
    assert any(re.search(r"first commit", o, re.I) for o in wrong), "a distractor says the first commit"
    assert any(re.search(r"remote", o, re.I) for o in wrong), "a distractor says the remote server"
    assert any("HEAD" in o["he"] for o in task.options), "he options keep HEAD in Latin"


# ---------------------------------------------------------------- docker helpers


def _dk(*args, stdin: str | None = None, timeout: int = 60):
    """docker with the script sent as bytes: LF endings reach the container on any host."""
    res = subprocess.run(
        ["docker", *args], capture_output=True, timeout=timeout,
        input=None if stdin is None else stdin.encode("utf-8"),
    )
    res.stdout = res.stdout.decode("utf-8", "replace")
    res.stderr = res.stderr.decode("utf-8", "replace")
    return res


def _lf(text: str) -> str:
    return text.replace("\r\n", "\n")


def _student(machine: str, code: str, timeout: int = 60):
    """Run shell code as `student` through a login shell (as the terminal does)."""
    return _dk(
        "exec", "-i", machine, "su", "-", "student", "-c", "bash -s",
        timeout=timeout, stdin=_lf(code),
    )


def _root(machine: str, script: Path, timeout: int = 60):
    first = _text(script).split("\n", 1)[0]
    shell = "bash" if "bash" in first else "sh"
    return _dk("exec", "-i", machine, shell, "-s", timeout=timeout, stdin=_lf(_text(script)))


def _setup(machine: str, task_id: str):
    res = _root(machine, _task_dir(task_id) / "setup.sh")
    assert res.returncode == 0, f"setup.sh of {task_id} failed ({res.returncode}): {res.stderr}"
    return res


def _solve(machine: str, task_id: str):
    sol = _student(machine, _text(_task_dir(task_id) / "solution.sh"))
    assert sol.returncode == 0, f"solution.sh of {task_id} failed: {sol.stdout}\n{sol.stderr}"


def _check(machine: str, task_id: str):
    from app.content import parse_check_output

    start = time.time()
    res = _root(machine, _task_dir(task_id) / "check.sh", timeout=60)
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
        assert len(parsed.items[i].hint) <= 300, f"{task_id}: hint {i} is over 300 characters"
    for line in res.stdout.splitlines():
        if line.startswith("FAIL"):
            assert re.fullmatch(r"FAIL \d+ \S.*", line.strip()), f"bad FAIL line: {line!r}"
    return res


def _assert_passing(machine: str, task_id: str, what: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert set(parsed.items) == set(range(1, n + 1)), res.stdout
    assert "FAIL" not in res.stdout, f"{task_id}: {what} was refused:\n{res.stdout}"
    assert res.returncode == 0 and parsed.passed, f"{task_id}: {what}:\n{res.stdout}"


def _out(machine: str, code: str) -> str:
    r = _student(machine, code)
    assert r.returncode == 0, f"{code!r} failed: {r.stdout}{r.stderr}"
    return r.stdout.strip()


def _put(machine: str, path: str, text: str):
    r = _student(machine, f"printf %s {shlex.quote(text)} > {path}")
    assert r.returncode == 0, r.stderr


def _hints(res) -> str:
    return " ".join(line for line in res.stdout.splitlines() if line.startswith("FAIL")).lower()


# reference solutions in the contract's terms (the lab's own solution.sh is tested separately)
SOL = {
    T1: f"""set -e
cd ~/project
git init -q -b main
git config user.name '{NAME}'
git config user.email '{EMAIL}'
git add README.md
git commit -q -m '{README_MSG}'
""",
    T2: f"""set -e
cd ~/project
echo '*.log' > .gitignore
git rm -q --cached app.log
git add .gitignore
git commit -q -m '{IGNORE_MSG}'
""",
    T3: f"""set -e
cd ~/project
git log --diff-filter=A --format=%h -- config.yml > {HASH_FILE}
""",
    T4: f"""set -e
cd ~/project
git diff -U0 -- settings.conf | grep '^+[^+]' | cut -c2- > {LINE_FILE}
""",
    T5: f"""set -e
cd ~/project
git switch -q -c feature
echo 'def login(): pass' > login.py
git add login.py
git commit -q -m '{FEATURE_MSG}'
git switch -q main
git merge -q --no-edit feature
""",
}


def _reference(machine: str, task_id: str):
    r = _student(machine, SOL[task_id])
    assert r.returncode == 0, f"reference for {task_id} failed: {r.stdout}{r.stderr}"


def _fresh(machine: str, task_id: str):
    _setup(machine, task_id)


def _adder(machine: str) -> str:
    return _out(machine, "cd ~/project && git log --diff-filter=A --format=%H -- config.yml")


def _by_subject(machine: str, pattern: str) -> str:
    return _out(machine, f"cd ~/project && git log --format=%H --grep={shlex.quote(pattern)} -n1")


def _diff_lines(machine: str) -> tuple[str, str]:
    new = _out(machine, "cd ~/project && git diff -U0 -- settings.conf | grep '^+[^+]' | cut -c2-")
    old = _out(machine, "cd ~/project && git diff -U0 -- settings.conf | grep '^-[^-]' | cut -c2-")
    return new, old


# ---------------------------------------------------------------- docker: every hands-on task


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
def test_setup_leaves_every_file_in_the_home_folder_owned_by_student(machine, task_id):
    """The lab's root has no CHOWN: setup must create the student's files as student."""
    _setup(machine, task_id)
    r = _dk("exec", machine, "find", HOME, "-xdev", "-not", "-user", "student", "-print")
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "", f"setup of {task_id} left files not owned by student: {r.stdout!r}"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_alone_builds_the_starting_state_and_solution_sh_passes_every_item(machine, task_id):
    _setup(machine, task_id)  # fresh container: only this task's setup (self-contained)
    _solve(machine, task_id)
    _assert_passing(machine, task_id, "the lab's solution.sh")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_the_exam_reference_solution_passes_every_item(machine, task_id):
    _setup(machine, task_id)
    _reference(machine, task_id)
    _assert_passing(machine, task_id, "the exam's reference solution")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_run_again_after_the_solution_restores_the_starting_state(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _setup(machine, task_id)  # Restart task / Next: setup on the student's current machine
    _assert_failing_with_hints(machine, task_id, "after setup re-ran over a solved task")
    if task_id in ANSWER_FILES:
        r = _student(machine, f"test -e ~/{ANSWER_FILES[task_id]}")
        assert r.returncode != 0, f"setup of {task_id} left ~/{ANSWER_FILES[task_id]} in place"
    if task_id == T1:
        r = _student(machine, "test -e ~/project/.git")
        assert r.returncode != 0, "setup of 01 left the student's repository in place"
    if task_id == T5:
        assert _out(machine, "cd ~/project && git branch --list feature") == ""


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_the_check_leaves_the_student_home_unchanged(machine, task_id):
    _setup(machine, task_id)
    _reference(machine, task_id)
    listing = "cd ~ && find . -xdev -type f | sort | xargs -d '\\n' sha256sum"
    before = _student(machine, listing).stdout
    _assert_passing(machine, task_id, "the reference solution")
    after = _student(machine, listing).stdout
    assert before == after, f"the check of {task_id} changed the student's home folder (the index?)"


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_a_hostile_repository_configuration_never_runs_as_root(machine, task_id):
    """The check looks at the student's repository as root: .git/config, hooks and filters are theirs."""
    _setup(machine, task_id)
    _reference(machine, task_id)
    marker = "/tmp/pwned-694"
    probe = f"sh -c 'id -u >> {marker}'"
    code = f"""set -e
rm -f {marker}
cd ~/project
mkdir -p ~/hooks
for h in post-index-change reference-transaction post-checkout post-commit pre-commit; do
  printf '#!/bin/sh\\nid -u >> {marker}\\nexit 0\\n' > ~/hooks/$h
  chmod +x ~/hooks/$h
done
printf '#!/bin/sh\\nid -u >> {marker}\\ncat\\n' > ~/clean.sh
printf '#!/bin/sh\\nid -u >> {marker}\\ncat "$1"\\n' > ~/tc.sh
printf '#!/bin/sh\\nid -u >> {marker}\\nexit 0\\n' > ~/ext.sh
chmod +x ~/clean.sh ~/tc.sh ~/ext.sh
git config core.fsmonitor "{probe}"
git config core.pager "{probe}; cat"
git config core.hooksPath ~/hooks
git config diff.external ~/ext.sh
git config diff.evil.textconv ~/tc.sh
git config filter.evil.clean ~/clean.sh
git config alias.status "!{probe}"
mkdir -p .git/info
echo '* diff=evil filter=evil' > .git/info/attributes
find . -path ./.git -prune -o -type f -exec touch {{}} +
"""
    r = _student(machine, code)
    assert r.returncode == 0, r.stderr
    # the setup of the probe: as student, plain git fires it (so the test is not vacuous)
    _student(machine, "cd ~/project && git status --porcelain >/dev/null 2>&1 || true")
    ran = _student(machine, f"cat {marker} 2>/dev/null || true").stdout.split()
    assert ran, "the hostile configuration did not fire for a plain `git status`; the exam probe is broken"
    _student(machine, f"rm -f {marker}")
    _student(machine, "cd ~/project && find . -path ./.git -prune -o -type f -exec touch {} +")
    res, parsed = _check(machine, task_id)
    assert set(parsed.items) == set(range(1, _n_items(task_id) + 1)), res.stdout
    uids = _student(machine, f"cat {marker} 2>/dev/null || true").stdout.split()
    assert "0" not in uids, (
        f"the check of {task_id} ran the student's repository configuration as root: {uids}\n{res.stdout}"
    )


# ---------------------------------------------------------------- docker: 01 init and commit


@pytest.mark.docker
def test_01_near_misses_fail(machine):
    base = "cd ~/project && git init -q -b main && "
    cases = {
        "a wrong message (Add readme)": (
            base + f"git config user.name '{NAME}' && git config user.email '{EMAIL}' && "
            "git add README.md && git commit -q -m 'Add readme'"
        ),
        "the message Initial commit": (
            base + f"git config user.name '{NAME}' && git config user.email '{EMAIL}' && "
            "git add README.md && git commit -q -m 'Initial commit'"
        ),
        "a global identity instead of a local one": (
            f"git config --global user.name '{NAME}' && git config --global user.email '{EMAIL}' && "
            + base + "git add README.md && git commit -q -m 'Add README'"
        ),
        "only the name set locally": (
            base + f"git config user.name '{NAME}' && git config --global user.email '{EMAIL}' && "
            "git add README.md && git commit -q -m 'Add README'"
        ),
        "another identity": (
            base + "git config user.name 'Someone Else' && git config user.email 'x@example.com' && "
            "git add README.md && git commit -q -m 'Add README'"
        ),
        "an empty commit with the right message (README.md not in it)": (
            base + f"git config user.name '{NAME}' && git config user.email '{EMAIL}' && "
            "git commit -q --allow-empty -m 'Add README'"
        ),
        "README.md added but never committed": (
            base + f"git config user.name '{NAME}' && git config user.email '{EMAIL}' && "
            "git add README.md"
        ),
        "git init and identity only": (
            base + f"git config user.name '{NAME}' && git config user.email '{EMAIL}'"
        ),
        "no repository, only a hand-made .git folder": (
            "cd ~/project && mkdir -p .git/refs/heads .git/objects && "
            "echo 'ref: refs/heads/main' > .git/HEAD && "
            "printf '[user]\\n\\tname = Lab Student\\n\\temail = student@example.com\\n' > .git/config && "
            "echo 0123456789abcdef0123456789abcdef01234567 > .git/refs/heads/main"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T1)
        r = _student(machine, command)
        assert r.returncode == 0, f"{why}: {r.stderr}"
        res = _assert_failing_with_hints(machine, T1, f"for {why}")
        if "global" in why:
            assert re.search(r"local|config|user\.", _hints(res)), res.stdout


@pytest.mark.docker
def test_01_alternative_ways_pass(machine):
    ident = f"git config user.name '{NAME}' && git config user.email '{EMAIL}'"
    for why, command in {
        "git init with the default branch name": (
            f"cd ~/project && git init -q && {ident} && git add README.md && git commit -q -m 'Add README'"
        ),
        "git add . and a message body": (
            f"cd ~/project && git init -q -b main && {ident} && git add . && "
            "git commit -q -m 'Add README' -m 'First commit of the demo project'"
        ),
        "an identity set before init through the repository path": (
            f"git init -q ~/project && cd ~/project && {ident} && git add README.md && "
            "git commit -q -m 'Add README'"
        ),
        "a global identity as well as the local one": (
            f"git config --global user.name '{NAME}' && git config --global user.email '{EMAIL}' && "
            f"cd ~/project && git init -q && {ident} && git add README.md && git commit -q -m 'Add README'"
        ),
    }.items():
        _setup(machine, T1)
        r = _student(machine, command)
        assert r.returncode == 0, f"{why}: {r.stderr}"
        _assert_passing(machine, T1, why)


# ---------------------------------------------------------------- docker: 02 the .gitignore trap


@pytest.mark.docker
def test_02_setup_stages_app_log_and_there_is_no_gitignore(machine):
    _setup(machine, T2)
    assert _out(machine, "cd ~/project && git diff --cached --name-only") == "app.log"
    assert _out(machine, "cd ~/project && git log --format=%s") == README_MSG
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    assert _out(machine, "cd ~/project && test -e .gitignore; echo $?") == "1"
    assert _out(machine, "cd ~/project && git config --local user.name") == NAME
    assert _out(machine, "cd ~/project && git config --local user.email") == EMAIL
    assert _out(machine, "cd ~/project && git ls-tree -r --name-only HEAD | sort | tr '\\n' ' '").split() == [
        "README.md", "app.py",
    ]
    first = _out(machine, "cat ~/project/app.log")
    _setup(machine, T2)
    assert first != _out(machine, "cat ~/project/app.log"), "app.log content is not random per run"


@pytest.mark.docker
def test_02_the_trap_gitignore_alone_does_not_untrack_a_staged_file(machine):
    _setup(machine, T2)
    r = _student(
        machine,
        f"cd ~/project && echo '*.log' > .gitignore && git add .gitignore && git commit -q -m '{IGNORE_MSG}'",
    )
    assert r.returncode == 0, r.stderr
    assert "app.log" in _out(machine, "cd ~/project && git ls-tree -r --name-only HEAD")
    res = _assert_failing_with_hints(machine, T2, "when .gitignore was committed with app.log staged")
    assert re.search(r"staged|index|tracked|cached|rm", _hints(res)), (
        f"the hint must lead the student to the index, not to .gitignore:\n{res.stdout}"
    )


@pytest.mark.docker
def test_02_near_misses_fail(machine):
    commit = f"git commit -q -m '{IGNORE_MSG}'"
    cases = {
        ".gitignore written, app.log still staged, nothing committed": (
            "echo '*.log' > .gitignore"
        ),
        "app.log untracked but there is no .gitignore": (
            f"git rm -q --cached app.log && {commit} --allow-empty"
        ),
        "app.log deleted from disk with plain git rm": (
            f"echo '*.log' > .gitignore && git rm -q -f app.log && git add .gitignore && {commit}"
        ),
        "app.log deleted from disk and untracked": (
            f"echo '*.log' > .gitignore && git rm -q --cached app.log && rm app.log && "
            f"git add .gitignore && {commit}"
        ),
        "app.log overwritten": (
            f"echo '*.log' > .gitignore && git rm -q --cached app.log && echo x > app.log && "
            f"git add .gitignore && {commit}"
        ),
        "a pattern for app.log only": (
            f"echo 'app.log' > .gitignore && git rm -q --cached app.log && git add .gitignore && {commit}"
        ),
        "a pattern for *.txt": (
            f"echo '*.txt' > .gitignore && git rm -q --cached app.log && git add .gitignore && {commit}"
        ),
        "everything ignored (README.md too)": (
            f"echo '*' > .gitignore && git rm -q --cached app.log && git add -f .gitignore && {commit}"
        ),
        "the .gitignore in the home folder instead of the project": (
            f"echo '*.log' > ~/.gitignore && git rm -q --cached app.log && git commit -q --allow-empty -m '{IGNORE_MSG}'"
        ),
        "app.log forced back in with add -f": (
            f"echo '*.log' > .gitignore && git add -f app.log .gitignore && {commit}"
        ),
        "the right result with another commit message": (
            "echo '*.log' > .gitignore && git rm -q --cached app.log && git add .gitignore && "
            "git commit -q -m 'Add gitignore'"
        ),
        ".gitignore committed, app.log left out of the index only (not committed)": (
            f"echo '*.log' > .gitignore && git rm -q --cached app.log && git add .gitignore && {commit} && "
            "git add -f app.log"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T2)
        r = _student(machine, f"cd ~/project && {command}")
        assert r.returncode == 0, f"{why}: {r.stdout}{r.stderr}"
        _assert_failing_with_hints(machine, T2, f"for {why}")


@pytest.mark.docker
def test_02_alternative_ways_pass(machine):
    for why, command in {
        "git reset instead of git rm --cached": (
            f"echo '*.log' > .gitignore && git reset -q app.log && git add .gitignore && "
            f"git commit -q -m '{IGNORE_MSG}'"
        ),
        "a longer .gitignore with more patterns": (
            f"printf '# logs\\n*.log\\n*.tmp\\n' > .gitignore && git rm -q --cached app.log && "
            f"git add .gitignore && git commit -q -m '{IGNORE_MSG}'"
        ),
        "the first commit was wrong and is amended": (
            f"echo '*.log' > .gitignore && git add .gitignore && git commit -q -m '{IGNORE_MSG}' && "
            f"git rm -q --cached app.log && git commit -q --amend -m '{IGNORE_MSG}'"
        ),
        "git add -A after untracking": (
            f"echo '*.log' > .gitignore && git rm -q --cached app.log && git add -A && "
            f"git commit -q -m '{IGNORE_MSG}'"
        ),
    }.items():
        _setup(machine, T2)
        r = _student(machine, f"cd ~/project && {command}")
        assert r.returncode == 0, f"{why}: {r.stdout}{r.stderr}"
        _assert_passing(machine, T2, why)


# ---------------------------------------------------------------- docker: 03 find the commit


@pytest.mark.docker
def test_03_setup_builds_the_history_and_hashes_differ_between_runs(machine):
    _setup(machine, T3)
    subjects = _out(machine, "cd ~/project && git log --reverse --format=%s").splitlines()
    assert subjects == [
        "Add README", "Add app.py", "Draft config.yml layout", ADDER_MSG,
        "Update config.yml timeouts", "Add tests",
    ]
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    adder = _adder(machine)
    assert _by_subject(machine, "^Add service settings$") == adder
    draft = _by_subject(machine, "^Draft config")
    assert draft != adder
    assert "config.yml" not in _out(machine, f"cd ~/project && git show --name-only --format= {draft}")
    assert _out(machine, f"cd ~/project && git show --name-only --format= {adder}") == "config.yml"
    all_hashes = set(_out(machine, "cd ~/project && git log --format=%H").split())
    _setup(machine, T3)
    again = set(_out(machine, "cd ~/project && git log --format=%H").split())
    assert not (all_hashes & again), "setup must make different hashes in every run (random content/dates)"


@pytest.mark.docker
def test_03_the_wrong_hashes_fail_with_hints(machine):
    _setup(machine, T3)
    adder = _adder(machine)
    wrong = {
        "the commit that modified config.yml": _by_subject(machine, "^Update config.yml"),
        "the commit that only mentions config in its message": _by_subject(machine, "^Draft config"),
        "HEAD": _out(machine, "cd ~/project && git rev-parse HEAD"),
        "the first commit": _out(machine, "cd ~/project && git rev-list --max-parents=0 HEAD"),
        "the commit before the right one": _out(machine, f"cd ~/project && git rev-parse {adder}~1"),
        "the second commit": _by_subject(machine, "^Add app.py$"),
        "a hash that exists nowhere": "0123456789abcdef0123456789abcdef01234567",
    }
    for why, full in wrong.items():
        _put(machine, HASH_FILE, full[:7] + "\n")
        _assert_failing_with_hints(machine, T3, f"for {why} (short)")
        _put(machine, HASH_FILE, full + "\n")
        _assert_failing_with_hints(machine, T3, f"for {why} (full)")
    for why, text in {
        "an empty file": "",
        "the file name instead of a hash": "config.yml\n",
        "the commit message": f"{ADDER_MSG}\n",
        "the hash with the message after it": f"{adder[:7]} {ADDER_MSG}\n",
        "two hashes": f"{adder[:7]}\n{_by_subject(machine, '^Add tests')[:7]}\n",
        "only 5 characters": adder[:5] + "\n",
        "a hash with a letter that is not hex": adder[:6] + "z\n",
    }.items():
        _put(machine, HASH_FILE, text)
        _assert_failing_with_hints(machine, T3, f"for {why}")
    r = _student(machine, f"rm -f {HASH_FILE}")
    assert r.returncode == 0
    _assert_failing_with_hints(machine, T3, "with no answer file")


@pytest.mark.docker
def test_03_a_hash_from_another_run_fails(machine):
    _setup(machine, T3)
    _solve(machine, T3)
    old = _out(machine, f"cat {HASH_FILE}")
    old_full = _adder(machine)
    _setup(machine, T3)
    assert _adder(machine) != old_full
    _put(machine, HASH_FILE, old + "\n")
    _assert_failing_with_hints(machine, T3, "for the hash of the previous run")
    _put(machine, HASH_FILE, _adder(machine)[:7] + "\n")
    _assert_passing(machine, T3, "the hash of this run")


@pytest.mark.docker
def test_03_alternative_ways_pass(machine):
    _setup(machine, T3)
    adder = _adder(machine)
    for why, text in {
        "the full hash": adder + "\n",
        "a 7 character hash": adder[:7] + "\n",
        "a 10 character hash": adder[:10] + "\n",
        "no final newline": adder[:7],
        "spaces around the hash": f"  {adder[:8]}  \n",
    }.items():
        _put(machine, HASH_FILE, text)
        _assert_passing(machine, T3, why)
    r = _student(
        machine,
        f"cd ~/project && git log --oneline --diff-filter=A -- config.yml | cut -d' ' -f1 > {HASH_FILE}",
    )
    assert r.returncode == 0
    _assert_passing(machine, T3, "the hash from git log --oneline --diff-filter=A")


@pytest.mark.docker
def test_03_rewriting_history_cannot_move_the_answer(machine):
    """Forging: squash the history into one new root commit that 'adds' config.yml."""
    _setup(machine, T3)
    r = _student(
        machine,
        f"cd ~/project && git checkout -q --orphan flat && git add -A && "
        f"git commit -q -m '{ADDER_MSG}' && git branch -M flat main && "
        f"git log --format=%h -n1 > {HASH_FILE}",
    )
    assert r.returncode == 0, r.stdout + r.stderr
    _assert_failing_with_hints(machine, T3, "for a rewritten history")
    r = _student(
        machine,
        f"cd ~/project && git checkout -q --orphan flat2 && git rm -rq --cached . && git add config.yml && "
        f"git commit -q -m x && git branch -M flat2 main && git log --format=%h -n1 > {HASH_FILE}",
    )
    assert r.returncode == 0, r.stdout + r.stderr
    _assert_failing_with_hints(machine, T3, "for a second rewritten history")


# ---------------------------------------------------------------- docker: 04 the changed line


@pytest.mark.docker
def test_04_setup_leaves_one_uncommitted_line_that_differs_between_runs(machine):
    _setup(machine, T4)
    # unstaged modification only (porcelain " M"; _out strips, so look at the two status columns)
    assert _out(machine, "cd ~/project && git status --porcelain | cut -c1-2 | tr ' ' _") == "_M"
    assert _out(machine, "cd ~/project && git status --porcelain | cut -c4-") == "settings.conf"
    assert _out(machine, "cd ~/project && git diff --name-only") == "settings.conf"
    assert _out(machine, "cd ~/project && git diff --cached --name-only") == ""
    assert _out(machine, "cd ~/project && wc -l < settings.conf") == "8"
    new, old = _diff_lines(machine)
    assert new and old and new != old and "\n" not in new + old
    assert "=" in new and re.search(r"\d", new) and re.search(r"\d", old)
    _setup(machine, T4)
    new2, old2 = _diff_lines(machine)
    assert (new, old) != (new2, old2), "the changed line must differ between setup runs"


@pytest.mark.docker
def test_04_wrong_answers_fail_with_hints(machine):
    _setup(machine, T4)
    new, old = _diff_lines(machine)
    other = _out(
        machine,
        f"cd ~/project && git show HEAD:settings.conf | grep -vxF {shlex.quote(old)} | head -n1",
    )
    whole = _out(machine, "cd ~/project && git diff -- settings.conf")
    for why, text in {
        "the old line (the minus line)": old + "\n",
        "the line with the plus sign": "+" + new + "\n",
        "the whole diff": whole + "\n",
        "a line that did not change": other + "\n",
        "the new line and the old line": new + "\n" + old + "\n",
        "an empty file": "",
        "the file name": "settings.conf\n",
        "the new line with a changed value": re.sub(r"\d(?=\D*$)", lambda m: str((int(m.group()) + 1) % 10), new) + "\n",
    }.items():
        _put(machine, LINE_FILE, text)
        _assert_failing_with_hints(machine, T4, f"for {why}")
    r = _student(machine, f"rm -f {LINE_FILE}")
    assert r.returncode == 0
    _assert_failing_with_hints(machine, T4, "with no answer file")


@pytest.mark.docker
def test_04_the_line_of_another_run_fails(machine):
    _setup(machine, T4)
    old_run_line, _ = _diff_lines(machine)
    _setup(machine, T4)
    new, _ = _diff_lines(machine)
    assert new != old_run_line
    _put(machine, LINE_FILE, old_run_line + "\n")
    _assert_failing_with_hints(machine, T4, "for the line of the previous run")
    _put(machine, LINE_FILE, new + "\n")
    _assert_passing(machine, T4, "the line of this run")


@pytest.mark.docker
def test_04_committing_or_reverting_the_change_fails_and_alternatives_pass(machine):
    _setup(machine, T4)
    new, _ = _diff_lines(machine)
    _put(machine, LINE_FILE, new + "\n")
    r = _student(machine, "cd ~/project && git commit -q -am 'Update settings'")
    assert r.returncode == 0, r.stderr
    _assert_failing_with_hints(machine, T4, "after the change was committed")
    _setup(machine, T4)
    new, _ = _diff_lines(machine)
    _put(machine, LINE_FILE, new + "\n")
    r = _student(machine, "cd ~/project && git checkout -q -- settings.conf")
    assert r.returncode == 0, r.stderr
    _assert_failing_with_hints(machine, T4, "after the change was reverted")
    _setup(machine, T4)
    new, _ = _diff_lines(machine)
    for why, text in {
        "no final newline": new,
        "whitespace around the line": f"  {new}  \n",
    }.items():
        _put(machine, LINE_FILE, text)
        _assert_passing(machine, T4, why)
    r = _student(machine, f"cd ~/project && grep -F {shlex.quote(new)} settings.conf > {LINE_FILE}")
    assert r.returncode == 0
    _assert_passing(machine, T4, "the line copied from the file itself")


# ---------------------------------------------------------------- docker: 05 branch and merge


@pytest.mark.docker
def test_05_setup_starts_on_main_with_two_commits_and_a_clean_tree(machine):
    _setup(machine, T5)
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    assert _out(machine, "cd ~/project && git log --reverse --format=%s").splitlines() == [
        "Add README", "Add app.py",
    ]
    assert _out(machine, "cd ~/project && git status --porcelain") == ""
    assert _out(machine, "cd ~/project && git branch --list feature") == ""


@pytest.mark.docker
def test_05_near_misses_fail(machine):
    mk = (
        "echo 'def login(): pass' > login.py && git add login.py && "
        f"git commit -q -m '{FEATURE_MSG}'"
    )
    cases = {
        "committed on feature but never merged, HEAD on feature": f"git switch -q -c feature && {mk}",
        "committed on feature, back on main, not merged": (
            f"git switch -q -c feature && {mk} && git switch -q main"
        ),
        "the branch is called feat": (
            f"git switch -q -c feat && {mk} && git switch -q main && git merge -q --no-edit feat"
        ),
        "the branch is called Feature": (
            f"git switch -q -c Feature && {mk} && git switch -q main && git merge -q --no-edit Feature"
        ),
        "a wrong commit message": (
            "git switch -q -c feature && echo x > login.py && git add login.py && "
            "git commit -q -m 'Add login page' && git switch -q main && git merge -q --no-edit feature"
        ),
        "a commit that does not add login.py": (
            f"git switch -q -c feature && echo x > other.py && git add other.py && "
            f"git commit -q -m '{FEATURE_MSG}' && git switch -q main && git merge -q --no-edit feature"
        ),
        "an empty feature branch merged (nothing new)": (
            "git switch -q -c feature && git switch -q main && git merge -q --no-edit feature"
        ),
        "login.py created on main, never committed": (
            "git branch feature && echo x > login.py"
        ),
        "login.py committed only on main, no feature branch": (
            f"echo x > login.py && git add login.py && git commit -q -m '{FEATURE_MSG}'"
        ),
        "main merged into feature instead of feature into main": (
            f"git switch -q -c feature && {mk} && git merge -q --no-edit main"
        ),
        "refs written by hand, no real commit": (
            "git rev-parse HEAD > .git/refs/heads/feature && echo x > login.py"
        ),
        "a forged ref to a commit that does not exist": (
            "echo 0123456789abcdef0123456789abcdef01234567 > .git/refs/heads/feature && echo x > login.py"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T5)
        r = _student(machine, f"cd ~/project && {command}")
        assert r.returncode == 0, f"{why}: {r.stdout}{r.stderr}"
        res = _assert_failing_with_hints(machine, T5, f"for {why}")
        if why.startswith("committed on feature"):
            assert re.search(r"merge|main", _hints(res)), res.stdout


@pytest.mark.docker
def test_05_every_merge_style_passes(machine):
    mk = (
        "echo 'def login(): pass' > login.py && git add login.py && "
        f"git commit -q -m '{FEATURE_MSG}'"
    )
    cases = {
        "fast-forward with git checkout -b": f"git checkout -q -b feature && {mk} && git checkout -q main && git merge -q feature",
        "git merge --no-ff": f"git switch -q -c feature && {mk} && git switch -q main && git merge -q --no-ff --no-edit feature",
        "a real merge commit (main moved on first)": (
            f"git switch -q -c feature && {mk} && git switch -q main && "
            "echo more >> README.md && git commit -q -am 'Update README' && git merge -q --no-edit feature"
        ),
        "more commits on feature before the merge": (
            f"git switch -q -c feature && {mk} && echo 'x = 1' > extra.py && git add extra.py && "
            "git commit -q -m 'Add extra' && git switch -q main && git merge -q --no-edit feature"
        ),
        "feature kept and a merge with -m": (
            f"git switch -q -c feature && {mk} && git switch -q main && "
            "git merge -q --no-ff -m 'Merge feature' feature"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T5)
        r = _student(machine, f"cd ~/project && {command}")
        assert r.returncode == 0, f"{why}: {r.stdout}{r.stderr}"
        _assert_passing(machine, T5, why)
