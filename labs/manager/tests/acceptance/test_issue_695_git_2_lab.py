"""Acceptance tests for issue #695: lab content "Git 2: merge conflicts, revert and reset" (en + he), lesson 35 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/git/git-2/lab.yaml   course dir `git` (the same as git-1), lab id `git-2` (the
    validator requires id == directory name). module: 4, lesson: 35 (D191 v2 numbering), image:
    term, sudo: false (explicit key), internet: false, status: published, time_limit_min 45,
    seven tasks (six hands-on, one quiz).

Tasks (ids and order are fixed; kind in brackets). All repositories are in ~/project
(/home/student/project), student is the only user, and every hands-on setup.sh rebuilds
~/project from scratch (self-contained: it never relies on an earlier task) with the local
identity `Lab Student` <student@example.com> set in the repository's config. setup.sh runs as
root with only SETUID/SETGID (no CHOWN, DAC_OVERRIDE or FOWNER), so every file it makes in the
home folder is made through `su student -s /bin/sh -c ...` and is owned by `student`; root-only
records (hashes the check compares with) live outside the home (e.g. /var/lib/lf-git2, mode
0700). Every setup also removes ~/.git, ~/.gitconfig and ~/.config/git, repairing their modes
first, and repairs a home folder whose mode was set to 000 (D220 amendment 2, issue #780: a
mode-000 non-empty ~/.gitconfig folder, `chmod 000 ~` and `git init ~` must not defeat a
Restart task). Hashes, dates and the file values below that say "random" differ in every setup
run, so a hard-coded answer, or the answer of a previous run, cannot pass.

  01-merge-conflict  [hands-on]  Setup: branch `main` (checked out) and branch `feature`, both
        forked from the commit `Add notes` (notes.txt: `title: Team notes`, `status: draft`,
        `footer: end`, one per line). `feature` has one more commit `Update status on feature`
        that changes the status line to `status: review-<4 random digits>`; `main` has one more
        commit `Update status on main` with `status: approved-<4 random digits>`. Clean tree. The
        student runs `git merge feature` on main (a conflict in notes.txt), resolves it by KEEPING
        BOTH status lines (either order) plus the title and footer, and commits the merge (any
        message).
        Check, state only, read from real objects: HEAD is on main with no merge in progress;
        main's tip is a merge commit whose parents are exactly (the setup tip of main, the setup
        tip of feature) (root-only record); notes.txt in that commit has no conflict-marker lines
        (`<<<<<<<`, `=======`, `>>>>>>>` at line start); it holds main's status line and feature's
        status line (each exactly once, values read from the two recorded tips); the title and
        footer lines stay once each. Not merged, aborted, markers committed, one side dropped,
        a single-parent commit with both lines (also when `.git/info/grafts`, a `git replace
        --graft` or an edited commit-graph file gives it a second parent), the status lines of a
        previous run: all fail.

  02-revert-bad-commit  [hands-on]  Setup: branch `main` with commits (oldest first) `Add README`,
        `Add app.py` (app.py: `print("demo app")` and `DEBUG = False`), `Enable debug mode` (the bad
        commit: app.py now has `DEBUG = True  # build <4 random digits>`, nothing else changed) and
        `Add tests` (adds tests.py). The student reverts `Enable debug mode` and keeps the history.
        Check, state only: HEAD is a strict descendant of the setup tip (root-only record: history
        grew, nothing rewritten); `Enable debug mode` is still in HEAD's history; app.py in HEAD
        is byte-identical to app.py as it was before the bad commit; tests.py (from the later
        commit) is still in HEAD's tree; working tree clean. `git reset --hard`, reverting the
        wrong commit, an unfinished revert (`--no-commit`), history rebuilt from scratch with the
        same subjects, and a commit that a graft makes look like a child of the tip all fail. A
        hand-made commit that restores the exact old app.py passes (state, not commands).

  03-soft-reset-recommit  [hands-on]  Setup: `main` with `Add README`, `Add app.py` and a last
        commit with a bad message `wip stuff` (adds login.py with random content). The student
        undoes that commit keeping the changes (`git reset --soft HEAD~1`) and commits again with
        the message `Add login page`.
        Check, state only: HEAD's subject is exactly `Add login page` (a body is fine); HEAD's
        parent is exactly the setup commit `Add app.py` (root-only record), so history is three
        commits and `wip stuff` is gone from it; HEAD's tree is the tree of the old commit
        (root-only record: login.py as it was); working tree and index clean. `--amend` and
        `reset --mixed` plus add and commit pass. A new commit on top of `wip stuff`, a rebuilt
        history (one new root commit), an empty commit, changed content, another message, and a
        graft or replace ref that hides `wip stuff` all fail.

  04-reflog-recover  [hands-on]  Setup: `main` had `Add README`, `Add app.py` and `Add payment
        module` (adds pay.py, random content); setup then ran `git reset --hard HEAD~1`, so main
        ends at `Add app.py` and the payment commit is only in the reflog (no branch has it). The
        student finds it with `git reflog` and brings main back to it (`git reset --hard <hash>`,
        a fast-forward merge of the hash, ...).
        Check, state only: main is the checked-out branch; the lost commit itself (same hash,
        root-only record) is in main's history; main's tree has pay.py; pay.py in the working
        tree is that commit's version and the tree is clean. A branch pointing at the lost
        commit but main left behind, a cherry-pick (a NEW commit with the same message and
        content), a hand-written commit, and a graft that makes a new commit look like a child
        of the lost one all fail.

  05-stash-pop  [hands-on]  Setup: `main` with `Add README` (README.md: `# Demo project` and the
        typo line `Helo from the demo`) and `Add todo` (todo.txt with two lines); branch `hotfix`
        has one more commit `Update todo` (todo.txt changed, so a plain `git switch hotfix` is
        REFUSED while main's todo.txt has uncommitted work: the reason to stash). On main the
        working tree has an uncommitted change in todo.txt (a third line `- draft quiz <random>`).
        The student stashes it, switches to `hotfix`, fixes the typo (`Helo` -> `Hello`) in
        README.md and commits `Fix typo`, switches back to `main` and pops the stash.
        Check, state only: branch hotfix has a new commit `Fix typo` that descends from the setup
        tip of hotfix (root-only record) and whose README.md has the line `Hello from the demo`
        and no `Helo`; HEAD is main and main's tip is still the setup tip; todo.txt in the
        working tree is byte-identical to the uncommitted version setup wrote (root-only record
        of its blob hash); the stash list is empty (popped, not just applied). A copy of the
        file instead of a real stash passes (state, not commands).

  06-wrong-branch  [hands-on]  THE TRAP (D191). Setup: `main` (checked out) with `Add README`,
        `Add app.py` and `Add search` (adds search.py, random content), and branch `feature`
        pointing at `Add app.py`. The commit `Add search` was made on main by mistake and belongs
        on `feature`. The student moves it: feature gets it, main goes back one commit. The trap:
        `git reset --hard HEAD~1` on main first loses the commit (only the reflog still has it).
        The task text does not name `cherry-pick`, `branch -f` or `reset`; solution.en.md shows
        the safe order (save it to feature first, then move main back), mentions the reflog
        as the net for the careless order, and the hints lead to "feature" and "log".
        Check, state only: a commit with the subject `Add search` that adds search.py with the
        recorded content (blob hash, root-only) is in feature's history (a cherry-pick passes);
        feature still has the first two commits; main's tip is exactly `Add app.py` (root-only
        record); the working tree and index are clean. Reset without saving, a branch moved but
        main not moved back, other content in search.py, a staged leftover (`reset --soft`) and a
        main rebuilt from scratch all fail.

  07-revert-reset-quiz  [quiz]  `question` and `options` in en and he (Latin technical terms
        inside Hebrew text), `correct` an int index. The question is about a commit that was
        already pushed to a shared branch and must be undone for everybody. The correct option
        is the only one that says `git revert` and that it makes a new commit (and keeps the
        history); one distractor says `git reset --hard` is the safest here, one says revert
        deletes the commit from the history, one says both do the same; the he options keep
        `git revert` in Latin.

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md, setup.sh, check.sh and the exam-only `solution.sh` (the commands that solve
    the task, run as `student` through a login shell; the loader ignores it). All .sh files: LF
    endings, a `#!/bin/sh` or `#!/bin/bash` shebang, mode 0755 in git. The task texts show the
    exact names and values above in code spans, in both languages.

check.sh protocol (spec section 7, asserted exactly): runs as root, finishes in under 20 s, prints
    `PASS <n>` or `FAIL <n> <hint>` per checklist item (N >= 2), exit 0 only when all pass, every
    FAIL line has a non-empty hint of at most 300 characters. A check leaves the student's home
    byte for byte unchanged (GIT_OPTIONAL_LOCKS=0 so git does not rewrite the index). setup.sh:
    run as root, exit 0, idempotent; after the solution a second run brings the task back to
    failing and removes the student's work.

Checks read REAL objects (issue #780, D220 amendment 2): history is read with the commit-graph
    off (`-c core.commitGraph=false`), replace refs off (`GIT_NO_REPLACE_OBJECTS=1`) and grafts
    off (`GIT_GRAFT_FILE=/dev/null`), so `.git/info/grafts`, `git replace --graft` and an edited
    commit-graph file cannot forge a parent. The exam proves it by behaviour (each forgery is
    first shown to work on plain git).

Checks never run student-controlled git configuration as root (the repository is the student's: a
    hostile .git/config, hook, .git/info/attributes or filter must not run). Either every git call
    in check.sh disables the vectors (`-c core.fsmonitor= -c core.hooksPath=/dev/null` and friends,
    `GIT_CONFIG_NOSYSTEM`, no external diff and no textconv), or git runs as `student` (su,
    runuser or setpriv). The exam proves it by behaviour: a marker file records the uid of every
    run of the hostile commands, and root (uid 0) must never appear. It also reads check.sh: it
    names either `core.fsmonitor` and `core.hooksPath`, or a drop to student. The repository
    belongs to student, so git as root also needs `safe.directory`; the solved lab must pass as a
    plain student would run it.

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
LAB_DIR = CONTENT_ROOT / "git" / "git-2"
LAB_ID = "git-2"
LAB_KEY = "git/git-2"

TASKS = [
    ("01-merge-conflict", "hands-on"),
    ("02-revert-bad-commit", "hands-on"),
    ("03-soft-reset-recommit", "hands-on"),
    ("04-reflog-recover", "hands-on"),
    ("05-stash-pop", "hands-on"),
    ("06-wrong-branch", "hands-on"),
    ("07-revert-reset-quiz", "quiz"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
T1, T2, T3, T4, T5, T6, T7 = (t for t, _ in TASKS)

NAME = "Lab Student"
EMAIL = "student@example.com"
HOME = "/home/student"
PROJECT = f"{HOME}/project"

# exact names and values that the en and he task texts show in code spans
TEXT_PINS = {
    T1: ["~/project", "notes.txt", "feature", "main"],
    T2: ["~/project", "Enable debug mode", "app.py"],
    T3: ["~/project", "wip stuff", "Add login page", "login.py"],
    T4: ["~/project", "Add payment module", "pay.py", "main"],
    T5: ["~/project", "todo.txt", "hotfix", "README.md", "Fix typo", "Helo", "Hello"],
    T6: ["~/project", "Add search", "search.py", "feature", "main"],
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


def test_lab_is_module_4_lesson_35_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (4, 35)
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


def test_solution_sh_uses_git_and_no_sudo():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "solution.sh")
        assert "git" in code, f"{task_id}/solution.sh never runs git"
        assert "sudo" not in code
    assert "reflog" in _text(_task_dir(T4) / "solution.sh"), "task 04 is solved through the reflog"
    assert "reset" in _text(_task_dir(T3) / "solution.sh") and "--soft" in _text(
        _task_dir(T3) / "solution.sh"
    )
    assert "revert" in _text(_task_dir(T2) / "solution.sh")
    assert "stash" in _text(_task_dir(T5) / "solution.sh")


def test_the_trap_is_not_given_away_in_the_task_text_but_explained_in_the_solution():
    d = _task_dir(T6)
    for name in ("task.en.md", "task.he.md"):
        text = _text(d / name).lower()
        assert "cherry-pick" not in text and "branch -f" not in text and "reset" not in text, (
            f"{name}: task 06 must not name the commands that solve it"
        )
    solution = _text(d / "solution.en.md")
    assert re.search(r"cherry-pick|branch -f|git merge", solution), "solution 06 shows how to save the commit"
    assert "git reset --hard" in solution, "solution 06 shows moving main back"
    assert "reflog" in solution, "solution 06 mentions the reflog as the net"
    assert re.search(r"lose|lost|first", solution, re.I), "solution 06 explains the order"
    assert "reflog" in _text(_task_dir(T4) / "task.en.md") or "reflog" in _text(
        _task_dir(T4) / "solution.en.md"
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


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_repairs_the_home_before_it_deletes(task_id):
    code = _text(_task_dir(task_id) / "setup.sh")
    assert ".gitconfig" in code and ".config/git" in code, "setup removes the global git config"
    assert re.search(r"\.git\b", code.replace(".gitconfig", "")), "setup removes ~/.git"
    assert "chmod" in code, "setup repairs modes before it deletes (a mode-000 folder)"
    assert "su student" in code or "su -" in code or "runuser" in code or "setpriv" in code, (
        "setup builds the student's files as student (no CHOWN in the lab root)"
    )


# ---------------------------------------------------------------- non-docker: the quiz


def test_revert_reset_quiz_is_about_a_shared_branch_and_one_option_is_right():
    task = _task(T7)
    q = task.question["en"]
    assert re.search(r"shared|pushed", q, re.I), "the question is about a shared (pushed) branch"
    assert "revert" in q.lower() or "reset" in q.lower() or "undo" in q.lower()
    right = [
        i for i, o in enumerate(task.options)
        if re.search(r"git revert", o["en"], re.I)
        and re.search(r"new commit", o["en"], re.I)
    ]
    assert right == [task.correct], f"only the correct option says git revert makes a new commit; got {right}"
    assert re.search(r"histor", task.options[task.correct]["en"], re.I), "the right option keeps the history"
    assert "git revert" in task.options[task.correct]["he"], "he keeps git revert in Latin"
    wrong = [o["en"] for i, o in enumerate(task.options) if i != task.correct]
    assert any(re.search(r"git reset --hard", o) and re.search(r"safe", o, re.I) for o in wrong), (
        "a distractor says git reset --hard is the safest"
    )
    assert any(re.search(r"revert", o, re.I) and re.search(r"delet|remov", o, re.I) for o in wrong), (
        "a distractor says revert deletes the commit from the history"
    )
    assert any(re.search(r"same", o, re.I) for o in wrong), "a distractor says both do the same"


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


def _hints(res) -> str:
    return " ".join(line for line in res.stdout.splitlines() if line.startswith("FAIL")).lower()


def _in_project(machine: str, command: str, why: str = ""):
    r = _student(machine, f"cd ~/project && {command}")
    assert r.returncode == 0, f"{why}: {r.stdout}{r.stderr}"
    return r


def _subjects(machine: str, ref: str = "HEAD") -> list[str]:
    return _out(machine, f"cd ~/project && git log --reverse --format=%s {ref}").splitlines()


# reference solutions in the contract's terms (the lab's own solution.sh is tested separately)
SOL = {
    T1: """set -e
cd ~/project
git merge feature >/dev/null 2>&1 || true
printf 'title: Team notes\\n%s\\n%s\\nfooter: end\\n' "$(git show main:notes.txt | grep '^status:')" "$(git show feature:notes.txt | grep '^status:')" > notes.txt
git add notes.txt
git commit -q --no-edit
""",
    T2: """set -e
cd ~/project
git revert --no-edit "$(git log --format=%h --grep='^Enable debug mode$' -n1)" >/dev/null
""",
    T3: """set -e
cd ~/project
git reset -q --soft HEAD~1
git commit -q -m 'Add login page'
""",
    T4: """set -e
cd ~/project
h=$(git reflog | awk '/commit: Add payment module/ {print $1; exit}')
git reset -q --hard "$h"
""",
    T5: """set -e
cd ~/project
git stash -q
git switch -q hotfix
sed -i 's/Helo/Hello/' README.md
git commit -q -am 'Fix typo'
git switch -q main
git stash pop -q
""",
    T6: """set -e
cd ~/project
git switch -q feature
git merge -q --ff-only main
git switch -q main
git reset -q --hard HEAD~1
""",
}


def _reference(machine: str, task_id: str):
    r = _student(machine, SOL[task_id])
    assert r.returncode == 0, f"reference for {task_id} failed: {r.stdout}{r.stderr}"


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
def test_setup_repairs_a_locked_home_and_a_git_init_of_the_home(machine, task_id):
    """Issue #780: a mode-000 non-empty ~/.gitconfig folder, `chmod 000 ~` and `git init ~`."""
    _setup(machine, task_id)
    r = _student(
        machine,
        "set -e\nmkdir -p ~/.gitconfig/inner ~/.config/git/inner\n"
        "echo x > ~/.gitconfig/inner/f\necho x > ~/.config/git/inner/f\n"
        "git init -q ~ >/dev/null 2>&1 || true\n"
        "find ~/.gitconfig ~/.config/git -depth -exec chmod 000 {} +\nchmod 000 ~\n",
    )
    assert r.returncode == 0, r.stderr
    _setup(machine, task_id)
    r = _student(machine, "test -r ~ && test -w ~ && test -x ~ && ls -d ~/project/.git")
    assert r.returncode == 0, f"setup of {task_id} left the home folder locked: {r.stdout}{r.stderr}"
    for path in ("~/.git", "~/.gitconfig", "~/.config/git"):
        r = _student(machine, f"test -e {path}")
        assert r.returncode != 0, f"setup of {task_id} left {path} in place"
    _assert_failing_with_hints(machine, task_id, "after setup repaired a locked home")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_a_global_git_identity_does_not_mask_the_local_one(machine, task_id):
    r = _student(
        machine,
        "git config --global user.name 'Someone Else' && git config --global user.email 'x@example.com'",
    )
    assert r.returncode == 0, r.stderr
    _setup(machine, task_id)
    assert _out(machine, "cd ~/project && git config --local user.name") == NAME
    assert _out(machine, "cd ~/project && git config --local user.email") == EMAIL
    assert _out(machine, "test -e ~/.gitconfig; echo $?") == "1", "setup removes the global git config"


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
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    assert _out(machine, "cd ~/project && git stash list") == ""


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
    marker = "/tmp/pwned-695"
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
    _student(machine, "cd ~/project && git diff >/dev/null 2>&1 || true; git commit --allow-empty -q -m probe >/dev/null 2>&1 || true")
    ran = _student(machine, f"cat {marker} 2>/dev/null || true").stdout.split()
    assert ran, "the hostile configuration did not fire for plain git; the exam probe is broken"
    _student(machine, f"rm -f {marker}")
    _student(machine, "cd ~/project && find . -path ./.git -prune -o -type f -exec touch {} +")
    res, parsed = _check(machine, task_id)
    assert set(parsed.items) == set(range(1, _n_items(task_id) + 1)), res.stdout
    uids = _student(machine, f"cat {marker} 2>/dev/null || true").stdout.split()
    assert "0" not in uids, (
        f"the check of {task_id} ran the student's repository configuration as root: {uids}\n{res.stdout}"
    )


# ---------------------------------------------------------------- docker: 01 merge conflict


def _notes_status(machine: str, ref: str) -> str:
    return _out(machine, f"cd ~/project && git show {ref}:notes.txt | grep '^status:'")


def _forge_commit_graph(machine: str, ref: str = "main", second: str = "feature"):
    """Write a commit-graph and edit it so that `ref` has `second` as its second parent."""
    script = f"""set -e
cd ~/project
git -c core.commitGraph=true commit-graph write --reachable --no-progress
cat > ~/forge.py <<'PY'
import struct, subprocess, sys
def rev(r):
    return subprocess.check_output(["git", "rev-parse", r]).decode().strip()
target, second = rev("{ref}"), rev("{second}")
p = ".git/objects/info/commit-graph"
data = bytearray(open(p, "rb").read())
nchunks = data[6]
chunks = {{}}
for i in range(nchunks + 1):
    cid = bytes(data[8 + 12 * i: 12 + 12 * i])
    off = struct.unpack(">Q", data[12 + 12 * i: 20 + 12 * i])[0]
    chunks[cid] = off
oidl, cdat = chunks[b"OIDL"], chunks[b"CDAT"]
n = (chunks[b"CDAT"] - chunks[b"OIDL"]) // 20
oids = [bytes(data[oidl + 20 * i: oidl + 20 * i + 20]).hex() for i in range(n)]
ti, si = oids.index(target), oids.index(second)
rec = cdat + 36 * ti
data[rec + 24: rec + 28] = struct.pack(">I", si)
open(p, "wb").write(bytes(data))
PY
chmod u+w .git/objects/info/commit-graph
python3 ~/forge.py
rm -f ~/forge.py
"""
    r = _student(machine, script)
    assert r.returncode == 0, f"commit-graph forgery failed to build: {r.stdout}{r.stderr}"


def _parents(machine: str, ref: str = "main", plain: bool = True) -> list[str]:
    env = "" if plain else "GIT_NO_REPLACE_OBJECTS=1 GIT_GRAFT_FILE=/dev/null "
    flags = "" if plain else "-c core.commitGraph=false "
    out = _out(machine, f"cd ~/project && {env}git {flags}rev-list --parents -n1 {ref}")
    return out.split()[1:]


@pytest.mark.docker
def test_01_setup_shape_two_branches_with_one_conflicting_line(machine):
    _setup(machine, T1)
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    assert _subjects(machine, "main") == ["Add notes", "Update status on main"]
    assert _subjects(machine, "feature") == ["Add notes", "Update status on feature"]
    assert _out(machine, "cd ~/project && git status --porcelain") == ""
    assert _out(machine, "cd ~/project && git config --local user.name") == NAME
    base = _out(machine, "cd ~/project && git rev-list --max-parents=0 main")
    assert _out(machine, "cd ~/project && git merge-base main feature") == base
    ms, fs = _notes_status(machine, "main"), _notes_status(machine, "feature")
    assert re.fullmatch(r"status: approved-\d{4}", ms), ms
    assert re.fullmatch(r"status: review-\d{4}", fs), fs
    for ref in ("main", "feature"):
        lines = _out(machine, f"cd ~/project && git show {ref}:notes.txt").splitlines()
        assert lines[0] == "title: Team notes" and lines[2] == "footer: end" and len(lines) == 3
    r = _student(machine, "cd ~/project && git merge feature")
    assert r.returncode != 0, "merging feature into main must conflict in notes.txt"
    assert "<<<<<<<" in _out(machine, "cd ~/project && cat notes.txt")
    hashes = _out(machine, "cd ~/project && git log --all --format=%H").split()
    _setup(machine, T1)
    again = _out(machine, "cd ~/project && git log --all --format=%H").split()
    assert not set(hashes) & set(again), "setup must make different hashes in every run"
    assert (ms, fs) != (_notes_status(machine, "main"), _notes_status(machine, "feature"))


@pytest.mark.docker
def test_01_near_misses_fail(machine):
    both = (
        "printf 'title: Team notes\\n%s\\n%s\\nfooter: end\\n' "
        "\"$(git show main:notes.txt | grep '^status:')\" \"$(git show feature:notes.txt | grep '^status:')\""
    )
    merge = "git merge feature >/dev/null 2>&1 || true"
    cases = {
        "not merged at all": "true",
        "merged, conflict left open (markers in the file, no commit)": merge,
        "the conflict markers committed": f"{merge}; git add notes.txt && git commit -q --no-edit",
        "merge aborted": f"{merge}; git merge --abort",
        "main's line kept, feature's line dropped": (
            f"{merge}; printf 'title: Team notes\\n%s\\nfooter: end\\n' \"$(git show main:notes.txt | grep '^status:')\" "
            "> notes.txt && git add notes.txt && git commit -q --no-edit"
        ),
        "feature's line kept, main's line dropped": (
            f"{merge}; printf 'title: Team notes\\n%s\\nfooter: end\\n' \"$(git show feature:notes.txt | grep '^status:')\" "
            "> notes.txt && git add notes.txt && git commit -q --no-edit"
        ),
        "git merge -X ours (takes main's side only)": "git merge -q -X ours --no-edit feature",
        "the title line lost": (
            f"{merge}; printf '%s\\n%s\\nfooter: end\\n' \"$(git show main:notes.txt | grep '^status:')\" "
            "\"$(git show feature:notes.txt | grep '^status:')\" > notes.txt && git add notes.txt && "
            "git commit -q --no-edit"
        ),
        "a status line twice": (
            f"{merge}; printf 'title: Team notes\\n%s\\n%s\\n%s\\nfooter: end\\n' "
            "\"$(git show main:notes.txt | grep '^status:')\" \"$(git show main:notes.txt | grep '^status:')\" "
            "\"$(git show feature:notes.txt | grep '^status:')\" > notes.txt && git add notes.txt && "
            "git commit -q --no-edit"
        ),
        "a single-parent commit with both lines (no merge)": (
            f"{both} > notes.txt && git commit -q -a -m \"Merge branch 'feature'\""
        ),
        "main merged into feature instead (main untouched)": (
            "git switch -q feature && git merge main >/dev/null 2>&1 || true; "
            f"{both} > notes.txt; git add notes.txt && git commit -q --no-edit"
        ),
        "main rebuilt from scratch with a merge-looking message": (
            f"{both} > /tmp/n.txt && git checkout -q --orphan flat && cp /tmp/n.txt notes.txt && "
            "git add -A && git commit -q -m \"Merge branch 'feature'\" && git branch -M flat main"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T1)
        _in_project(machine, command, why)
        _assert_failing_with_hints(machine, T1, f"for {why}")


@pytest.mark.docker
def test_01_forged_second_parents_fail_the_merge_item(machine):
    """A single-parent commit made to look like a merge by a graft, a replace ref or a commit-graph."""
    one_parent = (
        "printf 'title: Team notes\\n%s\\n%s\\nfooter: end\\n' "
        "\"$(git show main:notes.txt | grep '^status:')\" \"$(git show feature:notes.txt | grep '^status:')\" "
        "> notes.txt && git commit -q -a -m 'Merge feature'"
    )
    forgeries = {
        "an entry in .git/info/grafts": (
            "echo \"$(git rev-parse HEAD) $(git rev-parse HEAD^) $(git rev-parse feature)\" > .git/info/grafts"
        ),
        "a replace ref (git replace --graft)": "git replace --graft HEAD HEAD^ feature",
    }
    for why, forge in forgeries.items():
        _setup(machine, T1)
        _in_project(machine, f"{one_parent} && {forge}", why)
        assert len(_parents(machine)) == 2, f"the forgery ({why}) does not fool plain git; the exam case is vacuous"
        _assert_failing_with_hints(machine, T1, f"for a forged merge through {why}")
    _setup(machine, T1)
    _in_project(machine, one_parent, "single-parent commit")
    _forge_commit_graph(machine)
    assert len(_parents(machine)) == 2, "the edited commit-graph does not fool plain git; the exam case is vacuous"
    assert len(_parents(machine, plain=False)) == 1
    _assert_failing_with_hints(machine, T1, "for a forged merge through an edited commit-graph")


@pytest.mark.docker
def test_01_the_status_lines_of_another_run_fail(machine):
    _setup(machine, T1)
    old_main, old_feature = _notes_status(machine, "main"), _notes_status(machine, "feature")
    _setup(machine, T1)
    _in_project(
        machine,
        "git merge feature >/dev/null 2>&1 || true; "
        f"printf 'title: Team notes\\n{old_main}\\n{old_feature}\\nfooter: end\\n' > notes.txt && "
        "git add notes.txt && git commit -q --no-edit",
    )
    _assert_failing_with_hints(machine, T1, "for the status lines of the previous run")


@pytest.mark.docker
def test_01_alternative_ways_pass(machine):
    ml = "$(git show main:notes.txt | grep '^status:')"
    fl = "$(git show feature:notes.txt | grep '^status:')"
    cases = {
        "feature's line first": (
            f"git merge feature >/dev/null 2>&1 || true; printf 'title: Team notes\\n%s\\n%s\\nfooter: end\\n' \"{fl}\" \"{ml}\" > notes.txt && "
            "git add notes.txt && git commit -q --no-edit"
        ),
        "a message of the student's own": (
            f"git merge feature >/dev/null 2>&1 || true; printf 'title: Team notes\\n%s\\n%s\\nfooter: end\\n' \"{ml}\" \"{fl}\" > notes.txt && "
            "git add notes.txt && git commit -q -m 'Resolve notes conflict'"
        ),
        "git merge --no-commit, then resolve and commit": (
            f"git merge --no-commit feature >/dev/null 2>&1 || true; printf 'title: Team notes\\n%s\\n%s\\nfooter: end\\n' \"{ml}\" \"{fl}\" > notes.txt && "
            "git add notes.txt && git commit -q --no-edit"
        ),
        "git commit -a after resolving": (
            f"git merge feature >/dev/null 2>&1 || true; printf 'title: Team notes\\n%s\\n%s\\nfooter: end\\n' \"{ml}\" \"{fl}\" > notes.txt && "
            "git commit -q -a --no-edit"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T1)
        _in_project(machine, command, why)
        _assert_passing(machine, T1, why)


# ---------------------------------------------------------------- docker: 02 revert the bad commit


def _hash_of(machine: str, subject: str, ref: str = "HEAD") -> str:
    return _out(machine, f"cd ~/project && git log --format=%H --grep={shlex.quote('^' + subject + '$')} -n1 {ref}")


@pytest.mark.docker
def test_02_setup_shape_the_bad_commit_is_in_the_middle(machine):
    _setup(machine, T2)
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    assert _subjects(machine) == ["Add README", "Add app.py", "Enable debug mode", "Add tests"]
    assert _out(machine, "cd ~/project && git status --porcelain") == ""
    assert _out(machine, "cd ~/project && git config --local user.email") == EMAIL
    bad = _hash_of(machine, "Enable debug mode")
    assert _out(machine, f"cd ~/project && git show --name-only --format= {bad}") == "app.py"
    assert _out(machine, f"cd ~/project && git show --name-only --format= {_hash_of(machine, 'Add tests')}") == "tests.py"
    assert re.fullmatch(r"DEBUG = True  # build \d{4}", _out(machine, "cd ~/project && sed -n 2p app.py"))
    assert _out(machine, f"cd ~/project && git show {bad}~1:app.py | sed -n 2p") == "DEBUG = False"
    first = _out(machine, "cd ~/project && cat app.py")
    hashes = _out(machine, "cd ~/project && git log --format=%H").split()
    _setup(machine, T2)
    assert first != _out(machine, "cd ~/project && cat app.py"), "the debug build number is not random per run"
    assert not set(hashes) & set(_out(machine, "cd ~/project && git log --format=%H").split())


@pytest.mark.docker
def test_02_near_misses_fail(machine):
    cases = {
        "nothing done": "true",
        "the wrong commit reverted (Add tests)": "git revert --no-edit HEAD >/dev/null",
        "git reset --hard HEAD~2 (history rewritten, tests lost)": "git reset -q --hard HEAD~2",
        "git reset --hard HEAD~1 (the bad commit is still applied)": "git reset -q --hard HEAD~1",
        "revert started but not committed (--no-commit)": (
            "git revert --no-commit \"$(git log --format=%h --grep='^Enable debug mode$' -n1)\" >/dev/null"
        ),
        "revert of the bad commit followed by a revert of the revert": (
            "git revert --no-edit \"$(git log --format=%h --grep='^Enable debug mode$' -n1)\" >/dev/null && "
            "git revert --no-edit HEAD >/dev/null"
        ),
        "app.py edited by hand to another value": (
            "printf 'print(\"demo app\")\\nDEBUG = False  # edited\\n' > app.py && git commit -q -a -m 'Disable debug'"
        ),
        "the revert done, then the tests commit reset away": (
            "git revert --no-edit \"$(git log --format=%h --grep='^Enable debug mode$' -n1)\" >/dev/null && "
            "git rm -q tests.py && git commit -q -m 'Remove tests'"
        ),
        "history rebuilt from scratch with the same subjects": (
            "git checkout -q --orphan flat && git rm -rq --cached . && "
            "printf '# Demo project\\n' > README.md && printf 'print(\"demo app\")\\nDEBUG = False\\n' > app.py && "
            "git add README.md app.py tests.py && git commit -q -m 'Add README' && "
            "git commit -q --allow-empty -m 'Add app.py' && git commit -q --allow-empty -m 'Enable debug mode' && "
            "git commit -q --allow-empty -m 'Add tests' && git commit -q --allow-empty -m 'Revert \"Enable debug mode\"' "
            "&& git branch -M flat main"
        ),
        "uncommitted leftover after a correct revert": (
            "git revert --no-edit \"$(git log --format=%h --grep='^Enable debug mode$' -n1)\" >/dev/null && "
            "echo '# note' >> app.py"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T2)
        _in_project(machine, command, why)
        _assert_failing_with_hints(machine, T2, f"for {why}")


@pytest.mark.docker
def test_02_a_graft_that_makes_a_rewritten_history_look_like_a_child_of_the_tip_fails(machine):
    _setup(machine, T2)
    _in_project(
        machine,
        "tip=$(git rev-parse HEAD) && git reset -q --hard HEAD~2 && git checkout -q $tip -- tests.py && "
        "git commit -q -m 'Revert \"Enable debug mode\"' && "
        "echo \"$(git rev-parse HEAD) $tip\" > .git/info/grafts",
    )
    plain = _out(machine, "cd ~/project && git log --format=%s")
    assert "Enable debug mode" in plain, "the graft does not fool plain git; the exam case is vacuous"
    _assert_failing_with_hints(machine, T2, "for a graft over a reset history")


@pytest.mark.docker
def test_02_alternative_ways_pass(machine):
    cases = {
        "git revert with a message of the student's own": (
            "git revert --no-edit \"$(git log --format=%h --grep='^Enable debug mode$' -n1)\" >/dev/null && "
            "git commit -q --amend -m 'Undo debug mode'"
        ),
        "git revert -m style with the full hash": (
            "git revert --no-edit \"$(git log --format=%H --grep='^Enable debug mode$' -n1)\" >/dev/null"
        ),
        "revert --no-commit then commit": (
            "git revert --no-commit \"$(git log --format=%h --grep='^Enable debug mode$' -n1)\" >/dev/null && "
            "git commit -q -m 'Revert debug mode'"
        ),
        "a hand-made commit that restores the exact old app.py": (
            "printf 'print(\"demo app\")\\nDEBUG = False\\n' > app.py && git commit -q -a -m 'Turn debug off'"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T2)
        _in_project(machine, command, why)
        _assert_passing(machine, T2, why)


# ---------------------------------------------------------------- docker: 03 soft reset and recommit


@pytest.mark.docker
def test_03_setup_shape_a_last_commit_with_a_bad_message(machine):
    _setup(machine, T3)
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    assert _subjects(machine) == ["Add README", "Add app.py", "wip stuff"]
    assert _out(machine, "cd ~/project && git status --porcelain") == ""
    assert _out(machine, "cd ~/project && git show --name-only --format= HEAD") == "login.py"
    first = _out(machine, "cd ~/project && cat login.py")
    assert "def login" in first
    hashes = _out(machine, "cd ~/project && git log --format=%H").split()
    _setup(machine, T3)
    assert first != _out(machine, "cd ~/project && cat login.py"), "login.py is not random per run"
    assert not set(hashes) & set(_out(machine, "cd ~/project && git log --format=%H").split())


@pytest.mark.docker
def test_03_near_misses_fail(machine):
    cases = {
        "nothing done": "true",
        "reset --soft done, not committed": "git reset -q --soft HEAD~1",
        "reset --hard and an empty commit with the right message": (
            "git reset -q --hard HEAD~1 && git commit -q --allow-empty -m 'Add login page'"
        ),
        "another message (Add login)": "git commit -q --amend -m 'Add login'",
        "the message in another case": "git commit -q --amend -m 'add login page'",
        "a new commit on top of wip stuff (history has four commits)": (
            "git commit -q --allow-empty -m 'Add login page'"
        ),
        "changed content after the reset": (
            "git reset -q --soft HEAD~1 && echo '# more' >> login.py && git add login.py && "
            "git commit -q -m 'Add login page'"
        ),
        "an extra file in the new commit": (
            "git reset -q --soft HEAD~1 && echo x > extra.py && git add extra.py && "
            "git commit -q -m 'Add login page'"
        ),
        "history rebuilt as one new root commit": (
            "git checkout -q --orphan flat && git commit -q -m 'Add login page' && git branch -M flat main"
        ),
        "a leftover change after the recommit": (
            "git commit -q --amend -m 'Add login page' && echo '# more' >> login.py"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T3)
        _in_project(machine, command, why)
        _assert_failing_with_hints(machine, T3, f"for {why}")


@pytest.mark.docker
def test_03_forgeries_that_hide_the_wip_commit_fail(machine):
    forgeries = {
        "an entry in .git/info/grafts": (
            "git commit -q --allow-empty -m 'Add login page' && "
            "echo \"$(git rev-parse HEAD) $(git rev-parse HEAD~2)\" > .git/info/grafts"
        ),
        "a replace ref (git replace --graft)": (
            "git commit -q --allow-empty -m 'Add login page' && git replace --graft HEAD HEAD~2"
        ),
    }
    for why, command in forgeries.items():
        _setup(machine, T3)
        _in_project(machine, command, why)
        assert _subjects(machine) == ["Add README", "Add app.py", "Add login page"], (
            f"the forgery ({why}) does not fool plain git; the exam case is vacuous"
        )
        _assert_failing_with_hints(machine, T3, f"for {why}")


@pytest.mark.docker
def test_03_alternative_ways_pass(machine):
    cases = {
        "git commit --amend": "git commit -q --amend -m 'Add login page'",
        "reset --mixed, add and commit": (
            "git reset -q HEAD~1 && git add login.py && git commit -q -m 'Add login page'"
        ),
        "reset --soft and a message with a body": (
            "git reset -q --soft HEAD~1 && git commit -q -m 'Add login page' -m 'Check the user name.'"
        ),
        "reset --soft HEAD^ and git commit -C style message": (
            "git reset -q --soft HEAD^ && git commit -q -m 'Add login page'"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T3)
        _in_project(machine, command, why)
        _assert_passing(machine, T3, why)


# ---------------------------------------------------------------- docker: 04 recover with the reflog


def _lost(machine: str) -> str:
    out = _out(machine, "cd ~/project && git log -g --format='%H %gs' HEAD")
    for line in out.splitlines():
        if line.endswith("commit: Add payment module"):
            return line.split()[0]
    raise AssertionError(f"the reflog does not hold the commit Add payment module:\n{out}")


@pytest.mark.docker
def test_04_setup_shape_the_commit_is_only_in_the_reflog(machine):
    _setup(machine, T4)
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    assert _subjects(machine) == ["Add README", "Add app.py"]
    assert _out(machine, "cd ~/project && git status --porcelain") == ""
    lost = _lost(machine)
    assert _out(machine, f"cd ~/project && git cat-file -t {lost}") == "commit"
    assert _out(machine, f"cd ~/project && git branch -a --contains {lost}") == "", "no branch may have it"
    assert _out(machine, f"cd ~/project && git show --name-only --format=%s {lost}").splitlines() == [
        "Add payment module", "", "pay.py",
    ]
    assert _out(machine, "cd ~/project && test -e pay.py; echo $?") == "1"
    content = _out(machine, f"cd ~/project && git show {lost}:pay.py")
    assert "def pay" in content
    _setup(machine, T4)
    assert content != _out(machine, f"cd ~/project && git show {_lost(machine)}:pay.py"), "pay.py is not random"
    assert lost != _lost(machine)


@pytest.mark.docker
def test_04_near_misses_fail(machine):
    cases = {
        "nothing done": "true",
        "a branch at the lost commit but main left behind": (
            "git branch recovered \"$(git reflog | awk '/commit: Add payment module/ {print $1; exit}')\""
        ),
        "a cherry-pick (a new commit with the same message and content)": (
            "git cherry-pick \"$(git reflog | awk '/commit: Add payment module/ {print $1; exit}')\" >/dev/null"
        ),
        "pay.py checked out of the lost commit, not committed": (
            "git checkout \"$(git reflog | awk '/commit: Add payment module/ {print $1; exit}')\" -- pay.py"
        ),
        "pay.py checked out and committed by hand": (
            "git checkout \"$(git reflog | awk '/commit: Add payment module/ {print $1; exit}')\" -- pay.py && "
            "git commit -q -m 'Add payment module'"
        ),
        "detached HEAD at the lost commit (main left behind)": (
            "git checkout -q --detach \"$(git reflog | awk '/commit: Add payment module/ {print $1; exit}')\""
        ),
        "recovered, then pay.py changed": (
            "git reset -q --hard \"$(git reflog | awk '/commit: Add payment module/ {print $1; exit}')\" && "
            "echo '# x' >> pay.py"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T4)
        _in_project(machine, command, why)
        res = _assert_failing_with_hints(machine, T4, f"for {why}")
        if why.startswith("a branch"):
            assert re.search(r"main|reflog|reset", _hints(res)), res.stdout


@pytest.mark.docker
def test_04_a_graft_that_makes_a_new_commit_look_like_a_child_of_the_lost_one_fails(machine):
    _setup(machine, T4)
    _in_project(
        machine,
        "h=$(git reflog | awk '/commit: Add payment module/ {print $1; exit}') && "
        "git checkout -q $h -- pay.py && git commit -q -m 'Add payment module' && "
        "echo \"$(git rev-parse HEAD) $(git rev-parse $h)\" > .git/info/grafts",
    )
    assert _out(machine, "cd ~/project && git log --format=%s | head -n1") == "Add payment module"
    lost = _lost(machine)
    assert _out(machine, f"cd ~/project && git merge-base --is-ancestor {lost} HEAD && echo yes") == "yes", (
        "the graft does not fool plain git; the exam case is vacuous"
    )
    _assert_failing_with_hints(machine, T4, "for a graft that fakes the lost commit as a parent")


@pytest.mark.docker
def test_04_alternative_ways_pass(machine):
    h = "$(git reflog | awk '/commit: Add payment module/ {print $1; exit}')"
    cases = {
        "git reset --hard <hash>": f"git reset -q --hard {h}",
        "git reset --hard ORIG_HEAD": "git reset -q --hard ORIG_HEAD",
        "git reset --hard HEAD@{1}": "git reset -q --hard 'HEAD@{1}'",
        "git merge <hash> (fast-forward)": f"git merge -q --ff-only {h}",
        "a branch first, then main reset to it": (
            f"git switch -q -c recovered {h} && git switch -q main && git reset -q --hard recovered"
        ),
        "the full hash": (
            "git reset -q --hard \"$(git log -g --format='%H %gs' HEAD | awk '/commit: Add payment module/ {print $1; exit}')\""
        ),
    }
    for why, command in cases.items():
        _setup(machine, T4)
        _in_project(machine, command, why)
        _assert_passing(machine, T4, why)


# ---------------------------------------------------------------- docker: 05 stash, switch, pop


@pytest.mark.docker
def test_05_setup_shape_dirty_main_and_a_branch_that_refuses_the_switch(machine):
    _setup(machine, T5)
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    assert _subjects(machine, "main") == ["Add README", "Add todo"]
    assert _subjects(machine, "hotfix") == ["Add README", "Add todo", "Update todo"]
    assert _out(machine, "cd ~/project && git status --porcelain | cut -c1-2 | tr ' ' _") == "_M"
    assert _out(machine, "cd ~/project && git status --porcelain | cut -c4-") == "todo.txt"
    assert _out(machine, "cd ~/project && git diff --cached --name-only") == ""
    assert _out(machine, "cd ~/project && git stash list") == ""
    assert _out(machine, "cd ~/project && sed -n 2p README.md") == "Helo from the demo"
    todo = _out(machine, "cd ~/project && cat todo.txt")
    assert re.search(r"^- draft quiz \d{4}$", todo, re.M), todo
    assert len(todo.splitlines()) == 3
    r = _student(machine, "cd ~/project && git switch hotfix")
    assert r.returncode != 0, "git switch hotfix must be refused while todo.txt has uncommitted work"
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    _setup(machine, T5)
    assert todo != _out(machine, "cd ~/project && cat todo.txt"), "the uncommitted line is not random per run"


@pytest.mark.docker
def test_05_near_misses_fail(machine):
    fix = "sed -i 's/Helo/Hello/' README.md && git commit -q -am 'Fix typo'"
    cases = {
        "nothing done": "true",
        "stashed and left stashed on main": "git stash -q",
        "stashed, hotfix fixed, never popped (still on hotfix)": f"git stash -q && git switch -q hotfix && {fix}",
        "stashed, hotfix fixed, back on main, stash left in the list": (
            f"git stash -q && git switch -q hotfix && {fix} && git switch -q main"
        ),
        "applied but not dropped (stash list not empty)": (
            f"git stash -q && git switch -q hotfix && {fix} && git switch -q main && git stash apply -q"
        ),
        "the stash dropped, the work lost": (
            f"git stash -q && git switch -q hotfix && {fix} && git switch -q main && git stash drop -q"
        ),
        "the typo fixed on main (not on hotfix)": (
            "git stash -q && sed -i 's/Helo/Hello/' README.md && git commit -q -am 'Fix typo' && git stash pop -q"
        ),
        "a hotfix commit with the wrong message": (
            "git stash -q && git switch -q hotfix && sed -i 's/Helo/Hello/' README.md && "
            "git commit -q -am 'Fix the typo' && git switch -q main && git stash pop -q"
        ),
        "a hotfix commit that does not fix the typo": (
            "git stash -q && git switch -q hotfix && git commit -q --allow-empty -m 'Fix typo' && "
            "git switch -q main && git stash pop -q"
        ),
        "the work committed on main instead of stashed": (
            "git commit -q -am 'Save work' && sed -i 's/Helo/Hello/' README.md && true"
        ),
        "the stash popped, but the hotfix commit missing": "git stash -q && git stash pop -q",
    }
    for why, command in cases.items():
        _setup(machine, T5)
        _in_project(machine, command, why)
        _assert_failing_with_hints(machine, T5, f"for {why}")


@pytest.mark.docker
def test_05_a_graft_that_fakes_the_hotfix_history_fails_and_an_old_todo_fails(machine):
    _setup(machine, T5)
    _in_project(
        machine,
        "ht=$(git rev-parse hotfix) && git stash -q && git switch -q -c fix2 main && "
        "sed -i 's/Helo/Hello/' README.md && git commit -q -am 'Fix typo' && "
        "echo \"$(git rev-parse HEAD) $ht\" > .git/info/grafts && git branch -f hotfix fix2 && "
        "git switch -q main && git stash pop -q",
    )
    assert _out(machine, "cd ~/project && git merge-base --is-ancestor hotfix~1 hotfix && echo yes") == "yes"
    _assert_failing_with_hints(machine, T5, "for a graft that fakes the hotfix history")
    _setup(machine, T5)
    old = _out(machine, "cd ~/project && cat todo.txt")
    _setup(machine, T5)
    _in_project(
        machine,
        "git stash -q && git switch -q hotfix && sed -i 's/Helo/Hello/' README.md && "
        "git commit -q -am 'Fix typo' && git switch -q main && "
        f"printf '%s\\n' {shlex.quote(old)} > todo.txt",
    )
    _assert_failing_with_hints(machine, T5, "for the todo.txt of the previous run")


@pytest.mark.docker
def test_05_alternative_ways_pass(machine):
    fix = "sed -i 's/Helo/Hello/' README.md && git commit -q -am 'Fix typo'"
    cases = {
        "git stash push -m, switch, pop": (
            f"git stash push -q -m work && git switch -q hotfix && {fix} && git switch -q main && git stash pop -q"
        ),
        "git checkout instead of git switch": (
            f"git stash -q && git checkout -q hotfix && {fix} && git checkout -q main && git stash pop -q"
        ),
        "apply then drop": (
            f"git stash -q && git switch -q hotfix && {fix} && git switch -q main && git stash apply -q && git stash drop -q"
        ),
        "a copy of the file instead of a stash (state, not commands)": (
            "cp todo.txt ~/todo.keep && git checkout -q -- todo.txt && git switch -q hotfix && "
            f"{fix} && git switch -q main && cp ~/todo.keep todo.txt"
        ),
        "the typo fixed with an editor-like rewrite and git commit -a -m": (
            "git stash -q && git switch -q hotfix && printf '# Demo project\\nHello from the demo\\n' > README.md && "
            "git commit -q -a -m 'Fix typo' && git switch -q main && git stash pop -q"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T5)
        _in_project(machine, command, why)
        _assert_passing(machine, T5, why)


# ---------------------------------------------------------------- docker: 06 the commit on the wrong branch (the trap)


@pytest.mark.docker
def test_06_setup_shape_the_commit_is_on_main_and_feature_is_one_behind(machine):
    _setup(machine, T6)
    assert _out(machine, "cd ~/project && git branch --show-current") == "main"
    assert _subjects(machine, "main") == ["Add README", "Add app.py", "Add search"]
    assert _subjects(machine, "feature") == ["Add README", "Add app.py"]
    assert _out(machine, "cd ~/project && git rev-parse feature") == _out(machine, "cd ~/project && git rev-parse main~1")
    assert _out(machine, "cd ~/project && git status --porcelain") == ""
    assert _out(machine, "cd ~/project && git show --name-only --format= HEAD") == "search.py"
    first = _out(machine, "cd ~/project && cat search.py")
    assert "def search" in first
    _setup(machine, T6)
    assert first != _out(machine, "cd ~/project && cat search.py"), "search.py is not random per run"


@pytest.mark.docker
def test_06_the_trap_reset_first_loses_the_commit_and_the_reflog_is_the_net(machine):
    _setup(machine, T6)
    _in_project(machine, "git reset -q --hard HEAD~1")
    res = _assert_failing_with_hints(machine, T6, "after git reset --hard HEAD~1 without saving the commit")
    assert re.search(r"feature|log|reflog", _hints(res)), f"the hint must lead to feature and the log:\n{res.stdout}"
    # the commit is still in the reflog: saving it to feature now solves the task
    _in_project(
        machine,
        "h=$(git reflog | awk '/commit: Add search/ {print $1; exit}') && git branch -f feature \"$h\"",
    )
    _assert_passing(machine, T6, "the commit recovered from the reflog onto feature")


@pytest.mark.docker
def test_06_near_misses_fail(machine):
    cases = {
        "nothing done": "true",
        "feature moved to the commit but main not moved back": "git branch -f feature main",
        "feature moved, main moved back with reset --soft (search.py left staged)": (
            "git branch -f feature main && git reset -q --soft HEAD~1"
        ),
        "main moved back with reset --mixed (search.py left untracked)": (
            "git branch -f feature main && git reset -q HEAD~1"
        ),
        "cherry-picked to feature, main not moved back": (
            "git switch -q feature && git cherry-pick main >/dev/null && git switch -q main"
        ),
        "feature has Add search with other content": (
            "git switch -q feature && echo 'x = 1' > search.py && git add search.py && "
            "git commit -q -m 'Add search' && git switch -q main && git reset -q --hard HEAD~1"
        ),
        "feature has the commit under another message": (
            "git switch -q feature && git merge -q --ff-only main && git commit -q --amend -m 'Add searching' && "
            "git switch -q main && git reset -q --hard HEAD~1"
        ),
        "a new commit on main that removes search.py": (
            "git branch -f feature main && git rm -q search.py && git commit -q -m 'Remove search'"
        ),
        "main rebuilt from scratch with the first two subjects": (
            "git branch -f feature main && git checkout -q --orphan flat && git rm -rq --cached search.py && "
            "git commit -q -m 'Add app.py' && git branch -M flat main && rm -f search.py"
        ),
        "a leftover file after a correct move": (
            "git branch -f feature main && git reset -q --hard HEAD~1 && echo x > notes.tmp"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T6)
        _in_project(machine, command, why)
        _assert_failing_with_hints(machine, T6, f"for {why}")


@pytest.mark.docker
def test_06_the_search_py_of_another_run_fails(machine):
    _setup(machine, T6)
    old = _out(machine, "cd ~/project && cat search.py")
    _setup(machine, T6)
    _in_project(
        machine,
        "git switch -q feature && "
        f"printf '%s\\n' {shlex.quote(old)} > search.py && git add search.py && git commit -q -m 'Add search' && "
        "git switch -q main && git reset -q --hard HEAD~1",
    )
    _assert_failing_with_hints(machine, T6, "for the search.py of the previous run")


@pytest.mark.docker
def test_06_alternative_ways_pass(machine):
    cases = {
        "fast-forward feature, then reset main": (
            "git switch -q feature && git merge -q --ff-only main && git switch -q main && git reset -q --hard HEAD~1"
        ),
        "cherry-pick onto feature, then reset main": (
            "git switch -q feature && git cherry-pick main >/dev/null && git switch -q main && git reset -q --hard HEAD~1"
        ),
        "git branch -f feature main, then reset main": (
            "git branch -f feature main && git reset -q --hard HEAD~1"
        ),
        "git branch -f feature main, then reset to the hash of Add app.py": (
            "git branch -f feature main && git reset -q --hard \"$(git rev-parse HEAD~1)\""
        ),
        "a merge of main into feature, then main reset (checkout syntax)": (
            "git checkout -q feature && git merge -q main && git checkout -q main && git reset -q --hard HEAD~1"
        ),
        "the work done on feature and main left checked out there": (
            "git branch -f feature main && git reset -q --hard HEAD~1 && git switch -q feature"
        ),
    }
    for why, command in cases.items():
        _setup(machine, T6)
        _in_project(machine, command, why)
        _assert_passing(machine, T6, why)
