"""Acceptance tests for issue #840: the java-1 lab (Variables, types, operators, String).

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 7 lab 1 and section 6 P3
(theory, hints, "Why it works", the six style rules) and P5 (checks with lf-javacheck, under 15 s);
plan docs/superpowers/plans/2026-12-07-java-course.md tasks 9-10.

Contract fixed by this exam (the content author follows it; names of tasks are free)
-----------------------------------------------------------------------------------
1. Folder `labs/content/java/java-1/` with `lab.yaml` (`id: java-1`, `course: java`, `image: java`,
   `module: 1`, `lesson: 1`, en and he title and description, no internet, no sudo), `theory.en.md`
   and `theory.he.md`. 4 to 7 tasks in `lab.yaml`, at least two `quiz` and two `hands-on`. The
   exam discovers the hands-on tasks from `lab.yaml`; it never names a task.
2. Every hands-on task folder `tasks/<id>/` has `task`, `hint` and `solution` texts in en and he,
   and `setup.sh`, `check.sh`, `solution.sh` (LF endings, shebang, 100755 in git). Each solution
   text ends with a section titled "Why it works" (the Hebrew one ends with a last heading and
   a non-empty body). A hint never contains a line of the answer.
3. `check.sh` runs the student's code through `lf-javacheck` as `student`
   (`su student -s /bin/sh -c ...`), prints `PASS <n>` / `FAIL <n> <plain hint>` for every item of
   the checklist and exits 0 only when all pass. Untouched (after `setup.sh`), it fails.
4. The wrong-but-compiling answer is GENERIC, so no extra file is needed: after `solution.sh`, the
   exam rewrites the body of every `main` in the student's `.java` files into (a) an empty body
   and (b) a body that only prints `0`. Both compile; the check must fail with at least one
   `FAIL <n>` that has a plain, non-empty hint. So the checks must test what `main` prints (the
   one-JVM `lf-javacheck` way), not only that a file exists or compiles, and the solution must
   keep its work in `main` (or in code that `main` calls). A third mutant breaks the syntax of
   the solution; the check must fail and the hint must not show a stack trace or tool wording.
5. Each check finishes in under 15 s at 384 MB and 1 CPU in the real `lf-lab-java` image.

The docker cases carry `@pytest.mark.docker` (CI only). They build `lf-lab-java:exam` from
`labs/images/java` (or use the image named in `LF_LAB_JAVA_IMAGE`).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest
import yaml

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
CONTENT_ROOT = REPO_ROOT / "labs" / "content"
LAB_DIR = CONTENT_ROOT / "java" / "java-1"
JAVA_DIR = REPO_ROOT / "labs" / "images" / "java"
LAB_ID = "java-1"
EXAM_TAG = "lf-lab-java:exam"
BUILD_CAPS = (540, 300)  # attempt 1; one retry only after a timeout (D250 amendment 1)
HEBREW = re.compile("[֐-׿]")
MISSING = "<lab java-1 is missing>"


def text(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(REPO_ROOT)} is missing"
    return path.read_bytes().decode("utf-8")


def lab_data() -> dict:
    return yaml.safe_load(text(LAB_DIR / "lab.yaml"))


def tasks_of(kind: str) -> list[dict]:
    return [t for t in lab_data()["tasks"] if t.get("kind") == kind]


def hands_on_ids() -> list[str]:
    """Ids for parametrize; one sentinel when the lab is absent, so the cases fail (not skip)."""
    path = LAB_DIR / "lab.yaml"
    if not path.is_file():
        return [MISSING]
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        ids = [str(t["id"]) for t in data["tasks"] if t.get("kind") == "hands-on"]
    except Exception:  # a broken lab.yaml is reported by the loader case
        return [MISSING]
    return ids or [MISSING]


def tdir(tid: str) -> Path:
    assert tid != MISSING, "labs/content/java/java-1/lab.yaml is missing (the lab is not written)"
    return LAB_DIR / "tasks" / tid


def md_files() -> list[Path]:
    assert LAB_DIR.is_dir(), "labs/content/java/java-1/ is missing"
    return sorted(LAB_DIR.rglob("*.md"))


# ================================================================ the lab content


def test_the_lab_folder_has_the_course_image_module_and_lesson_the_issue_names():
    # catches: a lab left in the default course, a term image (no JDK, no lf-javacheck), a lab in
    # the wrong place of the syllabus (module 1, lesson 1)
    data = lab_data()
    assert data["id"] == LAB_ID
    assert data["course"] == "java"
    assert data["image"] == "java"
    assert (data["module"], data["lesson"]) == (1, 1)
    assert data.get("internet", False) is False
    assert data.get("sudo", False) is False


def test_the_lab_has_en_and_he_title_and_description():
    # catches: a lab with one language only
    data = lab_data()
    for key in ("title", "description"):
        for lang in ("en", "he"):
            assert str(data[key][lang]).strip(), f"{key}.{lang}"
    assert HEBREW.search(str(data["title"]["he"])), "the Hebrew title has no Hebrew"
    assert HEBREW.search(str(data["description"]["he"])), "the Hebrew description has no Hebrew"


def test_the_content_loader_loads_the_lab_without_errors():
    # catches: a lab the real loader refuses (a missing theory or hint, an unexecutable script,
    # a bad module or lesson), which a file-shape test cannot see
    from app.content import load_labs

    result = load_labs(CONTENT_ROOT)
    errors = {k: v for k, v in result.errors.items() if "java-1" in k.split("/")}
    assert not errors, errors
    assert LAB_ID in result.labs, sorted(result.labs)
    lab = result.labs[LAB_ID]
    assert (lab.course, lab.image, lab.module, lab.lesson) == ("java", "java", 1, 1)
    assert lab.has_theory
    assert lab.path.name == "java-1"
    for task in lab.tasks:
        if task.kind == "hands-on":
            assert task.has_hint, f"{task.id}: hint"
            assert task.checklist, f"{task.id}: checklist"


def test_the_lab_has_four_to_seven_tasks_with_two_quizzes_and_two_hands_on():
    # catches: too few tasks to teach the lesson, a lab with no real coding, or a lab that is a quiz
    tasks = lab_data()["tasks"]
    assert 4 <= len(tasks) <= 7, [t["id"] for t in tasks]
    assert len(tasks_of("quiz")) >= 2
    assert len(tasks_of("hands-on")) >= 2


def test_every_quiz_has_en_and_he_question_and_options_and_one_correct_answer():
    # catches: a quiz with one language, one option, a correct index out of range, duplicate options
    quizzes = tasks_of("quiz")
    assert quizzes, "no quiz"
    for quiz in quizzes:
        for lang in ("en", "he"):
            assert str(quiz["question"][lang]).strip(), f"{quiz['id']} question {lang}"
        assert HEBREW.search(str(quiz["question"]["he"])), f"{quiz['id']}: Hebrew question"
        options = quiz["options"]
        assert len(options) >= 3, f"{quiz['id']}: a quiz needs at least three options"
        for opt in options:
            for lang in ("en", "he"):
                assert str(opt[lang]).strip(), f"{quiz['id']} option {lang}"
        assert len({str(o["en"]).strip() for o in options}) == len(options), "duplicate options"
        assert isinstance(quiz["correct"], int) and 0 <= quiz["correct"] < len(options)


def test_theory_exists_in_en_and_he_with_hebrew_text():
    # catches: a missing Hebrew theory, a Hebrew file that is a copy of the English one
    en, he = text(LAB_DIR / "theory.en.md"), text(LAB_DIR / "theory.he.md")
    assert en.strip() and he.strip()
    assert HEBREW.search(he), "theory.he.md has no Hebrew text"
    assert not HEBREW.search(re.sub(r"```.*?```", "", en, flags=re.S)), "theory.en.md has Hebrew"


def _words(body: str) -> int:
    return len(re.findall(r"\w+", re.sub(r"```.*?```", "", body, flags=re.S)))


def test_theory_takes_about_ten_minutes_to_read():
    # catches: a three-line theory (rule 6 is a ceiling, but the panel must teach) and a chapter
    # (spec P3 rule 6: at most about 10 minutes, so about 2000 words of prose at 200 words a minute)
    for lang, low, high in (("en", 300, 2200), ("he", 250, 2400)):
        n = _words(text(LAB_DIR / f"theory.{lang}.md"))
        assert low <= n <= high, f"theory.{lang}.md has {n} words (want {low}..{high})"


def test_theory_has_three_parts_what_why_and_the_common_mistake():
    # catches: theory that is one wall of text (spec P3 rule 4: what it is, why it exists, the
    # common mistake)
    for lang in ("en", "he"):
        body = text(LAB_DIR / f"theory.{lang}.md")
        headings = re.findall(r"^#{2,4}\s+\S.*$", body, flags=re.M)
        assert len(headings) >= 3, f"theory.{lang}.md has {len(headings)} headings (want 3 or more)"
    en = text(LAB_DIR / "theory.en.md").lower()
    assert re.search(r"mistake|trap|pitfall|bug|gotcha", en), "no common mistake in the theory"


def test_theory_covers_the_points_of_the_lesson():
    # catches: a lesson that skips a point of the spec table (types, var, integer division,
    # overflow, == versus equals)
    en = text(LAB_DIR / "theory.en.md")
    low = en.lower()
    for word in ("int", "double", "boolean", "char", "String", "var", "equals"):
        assert re.search(rf"\b{word}\b", en), f"theory.en.md never mentions {word}"
    assert "overflow" in low, "theory.en.md never mentions overflow"
    assert re.search(r"integer division|divid", low), "theory.en.md never mentions integer division"
    assert "==" in en, "theory.en.md never shows =="


def test_every_code_example_is_at_most_15_lines():
    # catches: spec P3 rule 3, an example the student must scroll
    for path in md_files():
        for block in re.findall(r"```[^\n]*\n(.*?)```", text(path), flags=re.S):
            lines = [ln for ln in block.split("\n") if ln.strip()]
            assert len(lines) <= 15, f"{path.name}: an example of {len(lines)} lines"


@pytest.mark.parametrize("tid", hands_on_ids())
def test_hands_on_task_texts_exist_in_en_and_he(tid):
    # catches: a missing hint or Hebrew text, a Hebrew file that is a copy of the English one
    d = tdir(tid)
    for stem in ("task", "hint", "solution"):
        for lang in ("en", "he"):
            assert text(d / f"{stem}.{lang}.md").strip(), f"{stem}.{lang}.md is empty"
    for stem in ("task", "hint", "solution"):
        assert HEBREW.search(text(d / f"{stem}.he.md")), f"{stem}.he.md has no Hebrew text"
    item = next(t for t in lab_data()["tasks"] if t["id"] == tid)
    for entry in item["checklist"]:
        assert str(entry["en"]).strip() and str(entry["he"]).strip()


@pytest.mark.parametrize("tid", hands_on_ids())
def test_every_solution_text_ends_with_a_why_it_works_section(tid):
    # catches: a solution that is only a code block (spec P3: every java solution ends with
    # "Why it works", in simple words)
    en = text(tdir(tid) / "solution.en.md")
    headings = list(re.finditer(r"^#{1,6}\s+(.+?)\s*$", en, flags=re.M))
    assert headings and headings[-1].group(1).strip().rstrip(":").lower() == "why it works", (
        "the last heading of solution.en.md must be 'Why it works'"
    )
    assert en[headings[-1].end():].strip(), "'Why it works' is empty"
    he = text(tdir(tid) / "solution.he.md")
    last = list(re.finditer(r"^#{1,6}\s+(.+?)\s*$", he, flags=re.M))
    assert last, "solution.he.md has no closing explanation heading"
    assert len(he[last[-1].end():].strip()) >= 20, "the Hebrew 'Why it works' section is empty"
    assert "```" not in he[last[-1].end():], "the explanation is code, not words"


@pytest.mark.parametrize("tid", hands_on_ids())
def test_a_hint_points_to_the_next_step_and_never_contains_the_answer(tid):
    # catches: spec P3 rule 5, a hint that pastes the solution
    d = tdir(tid)
    sol = text(d / "solution.sh")
    answer_lines = {ln.strip() for ln in sol.split("\n") if len(ln.strip()) >= 30}
    for lang in ("en", "he"):
        hint = text(d / f"hint.{lang}.md")
        for line in answer_lines:
            assert line not in hint, f"hint.{lang}.md contains a line of the answer: {line!r}"
        assert len(hint.strip()) >= 20, f"hint.{lang}.md is too short to help"
        assert len(hint) < 1200, f"hint.{lang}.md is a lecture, not a hint"


@pytest.mark.parametrize("tid", hands_on_ids())
def test_scripts_are_lf_shell_scripts_executable_in_git(tid):
    # catches: CRLF endings (a Windows checkout breaks sh), a script committed as 100644
    for name in ("setup.sh", "check.sh", "solution.sh"):
        path = tdir(tid) / name
        body = text(path)
        assert "\r" not in body, f"{name} has CRLF endings"
        assert re.match(r"#!(/bin/(ba)?sh|/usr/bin/env (ba)?sh)\n", body), f"{name}: shebang"
        rel = str(path.relative_to(REPO_ROOT)).replace("\\", "/")
        tracked = subprocess.run(
            ["git", "ls-files", "-s", rel], capture_output=True, text=True, cwd=REPO_ROOT
        ).stdout.split()
        if tracked:
            assert tracked[0] == "100755", f"{name} is mode {tracked[0]} in git"
        elif sys.platform != "win32":
            assert path.stat().st_mode & stat.S_IXUSR, f"{name} is not executable"


@pytest.mark.parametrize("tid", hands_on_ids())
def test_check_sh_uses_lf_javacheck_as_the_student_and_is_deterministic(tid):
    # catches: a check that greps the source instead of running it, a check that runs javac as
    # root, a check that waits on the network or the clock
    body = text(tdir(tid) / "check.sh")
    assert "lf-javacheck" in body
    assert re.search(r"\bsu\s+(-\s+)?student\b", body), "lf-javacheck must run as the student"
    assert "PASS" in body and "FAIL" in body
    for noisy in ("curl", "wget", "ping ", "RANDOM", "$(date", "`date", "/dev/urandom", "nc "):
        assert noisy not in body, f"check.sh must be deterministic, found {noisy!r}"


@pytest.mark.parametrize("tid", hands_on_ids())
def test_solution_and_setup_do_not_use_the_network(tid):
    # catches: a solution that downloads its answer (labs have no network)
    for name in ("setup.sh", "solution.sh"):
        body = text(tdir(tid) / name)
        for noisy in ("curl", "wget", "git clone", "apt", "pip "):
            assert noisy not in body, f"{name}: {noisy!r}"


# ================================================================ the real image (docker, CI)


def _docker(*args: str, timeout: int = 600, check: bool = True, stdin: str | None = None):
    # bytes in and out: text mode would turn the script's line feeds into CRLF on Windows
    res = subprocess.run(
        ["docker", *args], capture_output=True, timeout=timeout,
        input=stdin.encode("utf-8") if stdin is not None else None,
    )
    res.stdout = res.stdout.decode("utf-8", "replace")
    res.stderr = res.stderr.decode("utf-8", "replace")
    if check:
        assert res.returncode == 0, f"docker {' '.join(args)} failed: {res.stderr}"
    return res


@pytest.fixture(scope="module")
def docker_available():
    if shutil.which("docker") is None:
        pytest.skip("docker is not installed")
    if _docker("info", check=False, timeout=60).returncode != 0:
        pytest.skip("the Docker daemon is not reachable")


_BUILT: dict[str, str] = {}


def _build_java_image() -> str:
    env_tag = os.environ.get("LF_LAB_JAVA_IMAGE")
    if env_tag:
        return env_tag
    if "tag" in _BUILT:
        return _BUILT["tag"]
    if "error" in _BUILT:
        raise AssertionError(_BUILT["error"])
    if not (JAVA_DIR / "Dockerfile").is_file():
        _BUILT["error"] = "labs/images/java/Dockerfile is missing"
        raise AssertionError(_BUILT["error"])
    cmd = ["docker", "build", "-t", EXAM_TAG]
    if os.environ.get("LF_APT_MIRRORS"):
        cmd += ["--build-arg", f"APT_MIRRORS={os.environ['LF_APT_MIRRORS']}"]
    cmd.append(str(JAVA_DIR))
    started = time.monotonic()
    reasons: list[str] = []
    for attempt, cap in enumerate(BUILD_CAPS, start=1):
        try:
            res = subprocess.run(cmd, capture_output=True, timeout=cap)
        except subprocess.TimeoutExpired as exc:
            partial = (exc.stdout or b"").decode("utf-8", "replace") + "\n"
            partial += (exc.stderr or b"").decode("utf-8", "replace")
            tail = "\n".join(partial.strip().splitlines()[-20:])
            reasons.append(f"attempt {attempt} timed out after {cap} s; last output:\n{tail}")
            continue  # only a timeout is retried
        if res.returncode == 0:
            _BUILT["tag"] = EXAM_TAG
            return EXAM_TAG
        out = res.stdout.decode("utf-8", "replace") + "\n" + res.stderr.decode("utf-8", "replace")
        tail = "\n".join(out.strip().splitlines()[-20:])
        reasons.append(f"attempt {attempt} failed (exit {res.returncode}); last output:\n{tail}")
        break  # a build that ran and failed is not retried
    _BUILT["error"] = (
        f"docker build of {EXAM_TAG} did not succeed ({round(time.monotonic() - started)} s "
        f"elapsed; caps {BUILD_CAPS[0]} s, then {BUILD_CAPS[1]} s after a timeout); "
        + "; ".join(reasons)
    )
    raise AssertionError(_BUILT["error"])


@pytest.fixture(scope="module")
def java_image(docker_available):
    return _build_java_image()


@pytest.fixture
def machine(java_image, request):
    out = _docker("info", "--format", "{{json .Runtimes}}", check=False, timeout=60).stdout
    try:
        runtimes = json.loads(out or "{}")
    except ValueError:
        runtimes = {}
    flag = ["--runtime=runsc"] if "runsc" in runtimes else []
    name = f"lf-exam-{uuid.uuid4().hex[:10]}"
    request.addfinalizer(
        lambda: subprocess.run(["docker", "rm", "-f", "-v", name], capture_output=True, timeout=120)
    )
    _docker(
        "run", "-d", "--name", name, *flag, "--log-driver", "none", "--network", "none",
        "--memory", "384m", "--memory-swap", "384m", "--cpus", "1", "--pids-limit", "256",
        "--cap-drop", "ALL", "--cap-add", "SETUID", "--cap-add", "SETGID",
        "--security-opt", "no-new-privileges",
        "--tmpfs", "/var/log/lf:size=16m,mode=0700",
        "--tmpfs", "/home/student:size=128m,mode=0755,uid=1001,gid=1001,exec",
        "--tmpfs", "/tmp:size=64m,mode=1777,exec",
        "--tmpfs", "/var/tmp:size=32m,mode=1777",
        "--tmpfs", "/run/lock:size=1m,mode=1777",
        "--tmpfs", "/var/mail:size=1m,mode=0755",
        "-e", "LF_BASE_PATH=/s/exam/term/",
        java_image,
    )
    deadline = time.time() + 40
    while time.time() < deadline:
        ready = _docker("exec", name, "test", "-f", "/home/student/.bashrc", check=False)
        if ready.returncode == 0:
            break
        time.sleep(0.5)
    else:
        raise AssertionError("the lab container never became ready")
    return name


def _interpreter(script: Path) -> str:
    first = text(script).split("\n", 1)[0]
    return [p for p in first[2:].split() if not p.endswith("/env")][-1]


def _as_root(machine: str, script: Path, timeout: int = 60):
    return _docker(
        "exec", "-i", machine, _interpreter(script), "-s",
        check=False, timeout=timeout, stdin=text(script),
    )


def _as_student(machine: str, script: Path):
    # a login shell, as the terminal is: the image's JVM options come from /etc/environment
    return _docker(
        "exec", "-i", machine, "su", "-", "student", "-c", f"{_interpreter(script)} -s",
        check=False, timeout=120, stdin=text(script),
    )


def _check(machine: str, tid: str):
    from app.content import parse_check_output

    item = next(t for t in lab_data()["tasks"] if t["id"] == tid)
    n_items = len(item["checklist"])
    start = time.time()
    res = _as_root(machine, tdir(tid) / "check.sh", timeout=60)
    took = time.time() - start
    assert took < 15, f"check.sh took {took:.1f} s at 384 MB and 1 CPU (spec P5: under 15 s)"
    return res, parse_check_output(res.stdout, res.returncode, n_items)


RAW = ("javac", "stack trace", "at java.", "lf-javacheck", "exception in thread", "c fail", "x 1 0")


def _assert_failed_with_a_helpful_item(res, parsed, what: str) -> None:
    assert res.returncode != 0 and not parsed.passed, f"{what} passed its check:\n{res.stdout}"
    failed = [(n, i) for n, i in sorted(parsed.items.items()) if not i.passed]
    assert failed, f"{what}: no FAIL <n> line:\n{res.stdout}"
    n, item = failed[0]
    assert item.hint and len(item.hint) >= 8, f"{what}: FAIL {n} has no helpful hint:\n{res.stdout}"
    low = res.stdout.lower()
    for raw in RAW:
        assert raw not in low, f"{what}: raw tool wording {raw!r} in the output:\n{res.stdout}"
    assert not re.search(r"^(C fail|C ok|X \d)", res.stdout, re.M), "lf-javacheck output leaked"


@pytest.mark.docker
@pytest.mark.parametrize("tid", hands_on_ids())
def test_docker_untouched_task_fails_its_check_with_a_helpful_item(machine, tid):
    # catches: a check that passes without any work, one that fails with no hint
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, "the untouched task")


@pytest.mark.docker
@pytest.mark.parametrize("tid", hands_on_ids())
def test_docker_the_solution_passes_every_item_in_under_15_seconds(machine, tid):
    # catches: a solution.sh that does not solve its own task, a check that never passes, a pass
    # that prints FAIL lines too, a check that reports fewer items than the checklist has
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    sol = _as_student(machine, tdir(tid) / "solution.sh")
    assert sol.returncode == 0, sol.stdout + sol.stderr
    res, parsed = _check(machine, tid)
    assert res.returncode == 0 and parsed.passed, res.stdout + res.stderr
    assert "FAIL" not in res.stdout, res.stdout
    n_items = len(next(t for t in lab_data()["tasks"] if t["id"] == tid)["checklist"])
    assert sorted(parsed.items) == list(range(1, n_items + 1)), res.stdout


@pytest.mark.docker
@pytest.mark.parametrize("tid", hands_on_ids())
def test_docker_the_check_is_repeatable_and_leaves_no_java_process(machine, tid):
    # catches: a check that changes the student's files, one that leaves a JVM running (memory
    # would not come back inside the session), a setup that cannot reset the task
    setup = tdir(tid) / "setup.sh"
    assert _as_root(machine, setup).returncode == 0
    assert _as_root(machine, setup).returncode == 0  # idempotent
    assert _as_student(machine, tdir(tid) / "solution.sh").returncode == 0
    first, _ = _check(machine, tid)
    second, parsed = _check(machine, tid)
    assert first.stdout == second.stdout and parsed.passed
    assert _docker("exec", machine, "pgrep", "-x", "java", check=False).returncode == 1
    assert _as_root(machine, setup).returncode == 0
    res, again = _check(machine, tid)
    assert not again.passed, "setup.sh did not restore the failing state:\n" + res.stdout


def _skip_literal(src: str, i: int) -> int:
    """If a string, char, text block or comment starts at i, return the index after it."""
    if src.startswith('"""', i):
        j = src.find('"""', i + 3)
        while j != -1 and src[j - 1] == "\\":
            j = src.find('"""', j + 1)
        return len(src) if j == -1 else j + 3
    if src[i] in "\"'":
        q, j = src[i], i + 1
        while j < len(src) and src[j] != q and src[j] != "\n":
            j += 2 if src[j] == "\\" else 1
        return j + 1
    if src.startswith("//", i):
        j = src.find("\n", i)
        return len(src) if j == -1 else j
    if src.startswith("/*", i):
        j = src.find("*/", i + 2)
        return len(src) if j == -1 else j + 2
    return i


def _main_bodies(src: str) -> list[tuple[int, int]]:
    """(start, end) of the inside of every `main` method's braces."""
    found = []
    for m in re.finditer(r"\bstatic\s+void\s+main\s*\([^)]*\)\s*(?:throws\s+[\w.,\s]+?)?\{", src):
        start, depth, i = m.end(), 1, m.end()
        while i < len(src) and depth:
            skipped = _skip_literal(src, i)
            if skipped != i:
                i = skipped
                continue
            depth += {"{": 1, "}": -1}.get(src[i], 0)
            i += 1
        if depth == 0:
            found.append((start, i - 1))
    return found


def _mutate(src: str, body: str) -> str:
    for start, end in reversed(_main_bodies(src)):
        src = src[:start] + body + src[end:]
    return src


def test_the_mutation_helper_replaces_only_the_main_body():
    # catches: an exam helper that mangles the solution (it would blame the lab for the exam)
    head = "class A {\n  static void main(String[] a) throws Exception {"
    tail = "\n  int f() { return 1; }\n}\n"
    src = head + '\n    p("}{");\n  }' + tail
    assert _mutate(src, " ") == head + " }" + tail
    assert _main_bodies("class B { void m() {} }") == []


def _student_java_files(machine: str) -> list[str]:
    res = _docker(
        "exec", machine, "find", "/home/student", "-name", "*.java", "-not", "-path", "*/.*",
        check=False,
    )
    return sorted(p for p in res.stdout.split("\n") if p.strip())


def _write_as_student(machine: str, path: str, body: str) -> None:
    res = _docker(
        "exec", "-i", machine, "su", "-", "student", "-c", f"cat > '{path}'",
        check=False, stdin=body,
    )
    assert res.returncode == 0, res.stderr


def _mutants(machine: str, tid: str, body: str | None) -> None:
    """Solve the task, then rewrite every main body (None: break the syntax) and make sure the
    result still compiles (for None nothing is compiled: the syntax is broken)."""
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    assert _as_student(machine, tdir(tid) / "solution.sh").returncode == 0
    files = _student_java_files(machine)
    assert files, "solution.sh wrote no .java file under /home/student"
    changed = 0
    for path in files:
        src = _docker("exec", machine, "cat", path).stdout
        if body is None:
            new = src.rstrip().rsplit("}", 1)[0] + "\n"
        else:
            new = _mutate(src, body)
        if new != src:
            changed += 1
            _write_as_student(machine, path, new)
    assert changed, (
        "no `static void main(...) {` in the solution's files: the checks must run the student's "
        "main through lf-javacheck, so the solution must have one"
    )
    if body is None:
        return
    for path in files:
        out = f"/tmp/m-{uuid.uuid4().hex[:8]}"
        compiled = _docker(
            "exec", machine, "su", "-", "student", "-c",
            f"javac -d {out} -sourcepath '{os.path.dirname(path)}' '{path}'",
            check=False, timeout=120,
        )
        assert compiled.returncode == 0, f"exam mutant does not compile: {compiled.stderr}"


@pytest.mark.docker
@pytest.mark.parametrize("tid", hands_on_ids())
@pytest.mark.parametrize(
    "label, body",
    [
        ("an empty main", "\n    "),
        ("a main that only prints 0", "\n        System.out.println(0);\n    "),
    ],
    ids=["empty-main", "prints-zero"],
)
def test_docker_a_wrong_but_compiling_answer_fails_with_a_helpful_item(machine, tid, label, body):
    # catches: a check that only looks for the file or for a clean compile, one that fails
    # without telling the student what to look at
    _mutants(machine, tid, body)
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, f"the solution with {label}")


@pytest.mark.docker
@pytest.mark.parametrize("tid", hands_on_ids())
def test_docker_an_answer_that_does_not_compile_fails_with_a_plain_item(machine, tid):
    # catches: a compile error shown as a raw javac or JVM stack (spec P5: the first error in
    # plain words, as a failed item), or a check that passes a file that does not build
    _mutants(machine, tid, None)
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, "the solution with a missing brace")
