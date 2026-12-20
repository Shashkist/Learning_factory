"""Acceptance tests for issue #842: the java-3 lab (Methods, arrays, program arguments).

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 7 lab 3 (parameters and
return values, overloading, arrays, `args`, `Integer.parseInt`) and section 6 P3 (theory, hints,
"Why it works", the six style rules) and P5 (checks with lf-javacheck, under 15 s); plan
docs/superpowers/plans/2026-12-07-java-course.md tasks 9-10 and 11-24.

Contract fixed by this exam (the content author follows it)
-----------------------------------------------------------
1. Folder `labs/content/java/java-3/` with `lab.yaml` (`id: java-3`, `course: java`, `image: java`,
   `module: 1`, `lesson: 3`, en and he title and description, no internet, no sudo), `theory.en.md`
   and `theory.he.md`. Five tasks, in this order and with these ids (folder names under `tasks/`
   for the hands-on ones):

       01-return-quiz     quiz        parameters and return values
       02-sum-args        hands-on    ~/sumargs/Main.java   (args + Integer.parseInt)
       03-overload-quiz   quiz        overloading (the question says "overload" or "same name")
       04-largest         hands-on    ~/largest/Main.java   (an array and a method with a return)
       05-array-quiz      quiz        arrays (index, length)

2. `02-sum-args`: `java Main 1 2 3` prints the sum of all the whole numbers given as arguments, on
   one line (`6`). At least one number is always given (lf-javacheck cannot run a case with no
   arguments: a blank line of the cases file is not a case). Negative numbers and numbers of more
   than one digit are valid. The solution reads `args` and calls `Integer.parseInt`.
   `04-largest`: `java Main 3 9 4` prints the largest of the whole numbers given (`9`), negative
   ones included, and at least one number is always given. The solution declares a method with a
   parameter and a return value (`static int largest(int[] numbers)` or similar), builds an `int[]`
   from `args`, and `main` prints what the method returns.
3. Checklist of each hands-on task (en and he, 4 items or more): item 1 says the file
   (`sumargs/Main.java`, `largest/Main.java`) exists, item 2 says it compiles and finishes, the
   items from 3 on are the behaviour. A wrong-but-compiling answer passes items 1 and 2 and fails
   an item from 3 on with a plain hint that names a concrete value (a digit) and the key words of
   the mistake (the WRONG table below, per family of wrong answers). A check script stops at its
   first failing item, so the items are ordered so that each family trips its own.
4. Every hands-on task folder `tasks/<id>/` has `task`, `hint` and `solution` texts in en and he,
   and `setup.sh`, `check.sh`, `solution.sh` (LF endings, shebang, 100755 in git). Each solution
   text ends with a section titled "Why it works" (the Hebrew one ends with a last heading and
   a non-empty body). A hint never contains a line of the answer.
5. `check.sh` runs the student's code through `lf-javacheck` as `student`
   (`su student -s /bin/sh -c ...`), prints `PASS <n>` / `FAIL <n> <plain hint>` for every item of
   the checklist and exits 0 only when all pass. Untouched (after `setup.sh`), it fails.
6. The wrong-but-compiling answers are of two kinds. (a) Per family, written out in this exam
   (`SUM_MUTANTS`, `LARGEST_MUTANTS`): each is the reference with ONE plausible mistake, and each is
   wrong on a documented set of probe inputs (`wrong_on`, verified against the real JVM, so the
   exam's own claim "only this family gets this case wrong" is itself tested). The probe sets are
   closed under reversing the arguments, so a mistake about the first or the last argument shows.
   (b) Generic: after `solution.sh`, the exam rewrites the student's `.java` files into mutants
   that all still compile: an empty `main` body, a `main` that only prints `0`, every counted `for`
   bound moved by one (off-by-one), every `for`/`while` loop with a braced body made to end at once
   or after its first round. Each must fail with at least one `FAIL <n>` with a plain, non-empty
   hint. A third kind breaks the syntax of the solution; the check must fail and the hint must not
   show a stack trace or tool wording.
7. Each check finishes in under 15 s at 384 MB and 1 CPU in the real `lf-lab-java` image,
   alone and with six such containers running the same check at the same time (the CI capacity
   setup).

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
LAB_DIR = CONTENT_ROOT / "java" / "java-3"
JAVA_DIR = REPO_ROOT / "labs" / "images" / "java"
LAB_ID = "java-3"
EXAM_TAG = "lf-lab-java:exam"
BUILD_CAPS = (540, 300)  # attempt 1; one retry only after a timeout (D250 amendment 1)
HEBREW = re.compile("[֐-׿]")
MISSING = "<lab java-3 is missing>"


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
    assert tid != MISSING, "labs/content/java/java-3/lab.yaml is missing (the lab is not written)"
    return LAB_DIR / "tasks" / tid


def md_files() -> list[Path]:
    assert LAB_DIR.is_dir(), "labs/content/java/java-3/ is missing"
    return sorted(LAB_DIR.rglob("*.md"))


# ================================================================ the lab content


def test_the_lab_folder_has_the_course_image_module_and_lesson_the_issue_names():
    # catches: a lab left in the default course, a term image (no JDK, no lf-javacheck), a lab in
    # the wrong place of the syllabus (module 1, lesson 3)
    data = lab_data()
    assert data["id"] == LAB_ID
    assert data["course"] == "java"
    assert data["image"] == "java"
    assert (data["module"], data["lesson"]) == (1, 3)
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
    errors = {k: v for k, v in result.errors.items() if "java-3" in k.split("/")}
    assert not errors, errors
    assert LAB_ID in result.labs, sorted(result.labs)
    lab = result.labs[LAB_ID]
    assert (lab.course, lab.image, lab.module, lab.lesson) == ("java", "java", 1, 3)
    assert lab.has_theory
    assert lab.path.name == "java-3"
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


PINNED = [
    ("01-return-quiz", "quiz"),
    ("02-sum-args", "hands-on"),
    ("03-overload-quiz", "quiz"),
    ("04-largest", "hands-on"),
    ("05-array-quiz", "quiz"),
]
TASK_FILE = {"02-sum-args": "sumargs/Main.java", "04-largest": "largest/Main.java"}


def test_the_tasks_are_the_five_the_contract_names_in_order():
    # catches: tasks that drift from the contract at the top of this file: the exam's wrong
    # answers (written for 02-sum-args and 04-largest) would then test nothing
    tasks = [(t["id"], t["kind"]) for t in lab_data()["tasks"]]
    assert tasks == PINNED, tasks


def test_one_quiz_asks_about_overloading():
    # catches: spec section 7 lab 3 names overloading; it may be a quiz, but it must be somewhere
    quiz = next(t for t in lab_data()["tasks"] if t["id"] == "03-overload-quiz")
    assert re.search(r"overload|same name", str(quiz["question"]["en"]), re.I), quiz["question"]


@pytest.mark.parametrize("tid", list(TASK_FILE))
def test_the_checklist_names_the_file_then_the_compile_then_the_behaviour(tid):
    # catches: a checklist whose item numbers do not line up with the exam's wrong answers (items
    # 1 and 2 are the file and the compile, the failure of a wrong answer must come from item 3 on)
    item = next(t for t in lab_data()["tasks"] if t["id"] == tid)
    entries = item["checklist"]
    assert len(entries) >= 4, f"{tid}: {len(entries)} checklist items (want 4 or more)"
    assert TASK_FILE[tid] in str(entries[0]["en"]), entries[0]
    assert re.search(r"compil", str(entries[1]["en"]), re.I), entries[1]


def _solution_source(tid: str) -> str:
    return text(tdir(tid) / "solution.sh")


def test_the_sum_solution_reads_args_and_parses_them():
    # catches: a task about program arguments whose answer never reads args or never parses them
    src = _solution_source("02-sum-args")
    assert re.search(r"\bargs\b", src) and "Integer.parseInt" in src
    assert "sumargs/Main.java" in src


def test_the_largest_solution_has_an_array_and_a_method_with_a_parameter_and_a_return_value():
    # catches: a lab on methods and arrays whose answer is all in main (spec section 7 lab 3)
    src = _solution_source("04-largest")
    assert re.search(r"\bint\s*\[\]", src), "no int[] array in the solution"
    method = re.search(
        r"\bstatic\s+(?!void\b)[\w\[\]]+\s+(?!main\b)\w+\s*\(\s*[\w\[\]]+\s+\w+", src
    )
    assert method, "no static method with a parameter and a return type (other than main)"
    assert re.search(r"\breturn\b", src)
    assert "largest/Main.java" in src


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
    # catches: a lesson that skips a point of the spec table (parameters and return values,
    # overloading, arrays, args, Integer.parseInt) or its classic mistake (an index out of bounds)
    en = text(LAB_DIR / "theory.en.md")
    low = en.lower()
    for word in ("parameter", "return", "void", "overload", "array", "length", "index", "args"):
        assert word in low, f"theory.en.md never mentions {word}"
    assert "Integer.parseInt" in en, "theory.en.md never shows Integer.parseInt"
    assert "String[] args" in en, "theory.en.md never shows String[] args"
    assert re.search(r"\bint\[\]", en), "theory.en.md never shows an int[] array"
    assert re.search(r"\[\s*0\s*\]", en), "theory.en.md never shows that counting starts at 0"
    assert re.search(r"ArrayIndexOutOfBounds|index out of bounds|out of range", en, re.I), (
        "theory.en.md never explains the classic mistake: an index past the end of the array"
    )
    assert re.search(r"NumberFormatException|not a (?:whole )?number", en, re.I), (
        "theory.en.md never says what happens when parseInt gets text that is not a number"
    )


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
    return _start_machine(java_image, request)


def _start_machine(java_image, request) -> str:
    out =_docker("info", "--format", "{{json .Runtimes}}", check=False, timeout=60).stdout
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


def _mask(src: str) -> str:
    """The source with strings, chars, text blocks and comments blanked (same length)."""
    out, i = list(src), 0
    while i < len(src):
        j = _skip_literal(src, i)
        if j == i:
            i += 1
            continue
        for k in range(i, min(j, len(src))):
            if out[k] != "\n":
                out[k] = " "
        i = j
    return "".join(out)


def _close_paren(masked: str, open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(masked)):
        depth += {"(": 1, ")": -1}.get(masked[i], 0)
        if depth == 0:
            return i
    return -1


def _loops(masked: str) -> list[tuple[str, int, int]]:
    """(keyword, index of the opening paren, index of the closing paren) of every for/while."""
    found = []
    for m in re.finditer(r"\b(for|while)\s*\(", masked):
        close = _close_paren(masked, m.end() - 1)
        if close != -1:
            found.append((m.group(1), m.end() - 1, close))
    return found


def _endless(masked: str) -> bool:
    return bool(re.search(r"\bwhile\s*\(\s*true\s*\)|\bfor\s*\(\s*;\s*;\s*\)", masked))


def _apply(src: str, edits: list[tuple[int, int, str]]) -> str:
    for start, end, new in sorted(edits, reverse=True):
        src = src[:start] + new + src[end:]
    return src


_SWAP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}


def _mutate_bound(src: str) -> str:
    """The off-by-one: the relational operator of every counted `for` condition moves by one."""
    masked, edits = _mask(src), []
    for kind, open_idx, close_idx in _loops(masked):
        parts = masked[open_idx + 1 : close_idx].split(";")
        if kind != "for" or len(parts) != 3:
            continue
        found = re.search(r"(?<![-<>=!])(<=|>=|<|>)(?![<>=])", parts[1])
        if found:
            base = open_idx + 1 + len(parts[0]) + 1
            edits.append((base + found.start(), base + found.end(), _SWAP[found.group(1)]))
    return _apply(src, edits)


def _mutate_end_early(src: str) -> str:
    """A loop that ends early: every braced for/while body starts with `if (true) break;`."""
    masked, edits = _mask(src), []
    if _endless(masked):
        return src
    for _kind, _open_idx, close_idx in _loops(masked):
        brace = re.match(r"\s*\{", masked[close_idx + 1 :])
        if brace:
            at = close_idx + 1 + brace.end()
            edits.append((at, at, " if (true) break;"))
    return _apply(src, edits)


def _mutate_stop_after_first(src: str) -> str:
    """A loop that stops after its first round (the case a uniform input never shows): every
    braced for/while body ends with `if (true) break;`, unless it already ends with a jump."""
    masked, edits = _mask(src), []
    if _endless(masked):
        return src
    for _kind, _open_idx, close_idx in _loops(masked):
        brace = re.match(r"\s*\{", masked[close_idx + 1 :])
        if not brace:
            continue
        start = close_idx + 1 + brace.end()
        depth, end = 1, start
        while end < len(masked) and depth:
            depth += {"{": 1, "}": -1}.get(masked[end], 0)
            end += 1
        if depth:
            continue
        body = masked[start : end - 1]
        if re.search(r"(?:^|[;{}])\s*(return|break|continue|throw)\b[^;{}]*;\s*$", body):
            continue  # a statement after an unconditional jump would not compile
        edits.append((end - 1, end - 1, " if (true) break; "))
    return _apply(src, edits)


MUTATORS = {
    "off-by-one-bound": _mutate_bound,
    "loop-ends-early": _mutate_end_early,
    "loop-stops-after-first": _mutate_stop_after_first,
}

_SAMPLE = """class A {
  static void main(String[] a) {
    for (int i = 0; i < a.length; i++) { System.out.println("for (;i<2;) break;"); }
    for (int i = 9; i > 0; i -= 2) { if (i == 3) break; }
    for (String s : a) { continue; }
    int k = 0; while (k < 3) { k++; }
    switch (k) { case 1: k = 2; break; default: k = 3; }
    Runnable r = () -> { };
  }
}
"""


def test_the_mutation_helpers_change_only_loops_and_breaks_in_code():
    # catches: an exam helper that mangles the solution (it would blame the lab for the exam)
    bound = _mutate_bound(_SAMPLE)
    assert "i <= a.length" in bound
    assert "int i = 9; i >= 0; i -= 2" in bound and "int i = 9; i > 0" not in bound
    assert "k < 3" in bound and "for (String s : a)" in bound and "->" in bound
    assert '"for (;i<2;) break;"' in bound
    early = _mutate_end_early(_SAMPLE)
    assert early.count("if (true) break;") == 4
    assert "for (String s : a) { if (true) break; continue; }" in early
    last = _mutate_stop_after_first(_SAMPLE)
    assert last.count("if (true) break;") == 3  # not the loop that ends with `continue;`
    assert "for (String s : a) { continue; }" in last and "k++;  if (true) break; }" in last
    assert _mutate_end_early("for (;;) { }") == "for (;;) { }"
    assert _mutate_bound("class B { }") == "class B { }"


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


def _solve_and_rewrite(machine: str, tid: str, rewrite) -> list[str]:
    """Reset the task, run its solution as the student, rewrite every .java file with
    `rewrite(src)` and return the files that changed."""
    # a clean home: files of an earlier task (already rewritten) must not count for this one
    _docker(
        "exec", machine, "su", "-", "student", "-c",
        "find /home/student -name '*.java' -not -path '*/.*' -delete",
        check=False,
    )
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    assert _as_student(machine, tdir(tid) / "solution.sh").returncode == 0
    files = _student_java_files(machine)
    assert files, "solution.sh wrote no .java file under /home/student"
    changed = []
    for path in files:
        src = _docker("exec", machine, "cat", path).stdout
        new = rewrite(src)
        if new != src:
            changed.append(path)
            _write_as_student(machine, path, new)
    return changed


def _assert_compiles(machine: str, path: str) -> None:
    out = f"/tmp/m-{uuid.uuid4().hex[:8]}"
    compiled = _docker(
        "exec", machine, "su", "-", "student", "-c",
        f"javac -d {out} -sourcepath '{os.path.dirname(path)}' '{path}'",
        check=False, timeout=120,
    )
    assert compiled.returncode == 0, f"exam mutant does not compile: {compiled.stderr}"


def _mutants(machine: str, tid: str, body: str | None) -> None:
    """Solve the task, then rewrite every main body (None: break the syntax). A rewritten
    file must still compile (for None nothing is compiled: the syntax is broken)."""

    def rewrite(src: str) -> str:
        if body is None:
            return src.rstrip().rsplit("}", 1)[0] + "\n"
        return _mutate(src, body)

    changed = _solve_and_rewrite(machine, tid, rewrite)
    assert changed, (
        "no `static void main(...) {` in the solution's files: the checks must run the student's "
        "main through lf-javacheck, so the solution must have one"
    )
    if body is not None:
        for path in _student_java_files(machine):
            _assert_compiles(machine, path)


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
@pytest.mark.parametrize("name", list(MUTATORS))
def test_docker_a_loop_mistake_fails_every_check_it_applies_to(machine, name):
    # catches: a check that tests only the easy case (a loop bound one too far, a loop that ends
    # early or after its first round), one that fails these without a hint, and a lab whose
    # solutions never use the construct (the mutant would apply nowhere)
    ids = hands_on_ids()
    assert ids != [MISSING], "labs/content/java/java-3/lab.yaml is missing (the lab is not written)"
    applied = []
    for tid in ids:
        changed = _solve_and_rewrite(machine, tid, MUTATORS[name])
        if not changed:
            continue
        applied.append(tid)
        for path in _student_java_files(machine):
            _assert_compiles(machine, path)
        res, parsed = _check(machine, tid)
        _assert_failed_with_a_helpful_item(res, parsed, f"{tid} with the mutant {name}")
    assert applied, f"the mutant {name} applies to no hands-on solution of the lab"


def test_the_hands_on_solutions_use_loops_so_the_mutants_apply():
    # catches: a lesson on arrays whose hands-on tasks never need a counted loop or a braced loop
    # body (spec section 7 lab 3: arrays and args are walked with a for loop)
    sources = {tid: text(tdir(tid) / "solution.sh") for tid in hands_on_ids()}
    assert sources, "no hands-on task"
    for name, mutate in MUTATORS.items():
        assert any(mutate(src) != src for src in sources.values()), (
            f"no hands-on solution.sh can be mutated by {name}: the solutions must have a counted "
            "`for` with a < <= > >= bound and a braced for/while body"
        )


@pytest.mark.docker
@pytest.mark.parametrize("tid", hands_on_ids())
def test_docker_six_checks_at_once_each_finish_under_15_seconds(java_image, request, tid):
    # catches: a check that is fast alone but not in the CI capacity setup of spec P5: six lab
    # containers (384 MB and 1 CPU each) running the same check at the same time
    from concurrent.futures import ThreadPoolExecutor

    tdir(tid)  # fails clearly when the lab is missing
    names = [_start_machine(java_image, request) for _ in range(6)]
    for name in names:
        assert _as_root(name, tdir(tid) / "setup.sh").returncode == 0
        assert _as_student(name, tdir(tid) / "solution.sh").returncode == 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda name: _check(name, tid), names))  # each asserts < 15 s
    for res, parsed in results:
        assert res.returncode == 0 and parsed.passed, res.stdout + res.stderr


@pytest.mark.docker
@pytest.mark.parametrize("tid", hands_on_ids())
def test_docker_an_answer_that_does_not_compile_fails_with_a_plain_item(machine, tid):
    # catches: a compile error shown as a raw javac or JVM stack (spec P5: the first error in
    # plain words, as a failed item), or a check that passes a file that does not build
    _mutants(machine, tid, None)
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, "the solution with a missing brace")


# ================================================================ wrong answers by family (docker)

SUM_REF = """public class Main {
    public static void main(String[] args) {
        int total = 0;
        for (int i = 0; i < args.length; i++) {
            total += Integer.parseInt(args[i]);
        }
        System.out.println(total);
    }
}
"""

LARGEST_REF = """public class Main {
    static int largest(int[] numbers) {
        int best = numbers[0];
        for (int i = 1; i < numbers.length; i++) {
            if (numbers[i] > best) {
                best = numbers[i];
            }
        }
        return best;
    }

    public static void main(String[] args) {
        int[] numbers = new int[args.length];
        for (int i = 0; i < args.length; i++) {
            numbers[i] = Integer.parseInt(args[i]);
        }
        System.out.println(largest(numbers));
    }
}
"""

# Probe inputs: one case per line, closed under reversing the arguments, so a mistake about the
# first or the last argument (or about the order) shows. They are the exam's own evidence that
# each wrong answer below is wrong where the table says; the lab's checks choose their own cases.
SUM_PROBES = [
    "7", "1 2 3", "3 2 1", "10 20 12", "12 20 10", "-5 8", "8 -5", "4 6", "6 4",
    "100 1 1 1", "1 1 1 100", "0 5", "5 0",
]
LARGEST_PROBES = [
    "5", "3 9 4", "4 9 3", "9 3 4", "4 3 9", "-5 -2 -9", "-9 -2 -5", "9 10", "10 9",
    "100 25 7", "7 25 100", "2 8", "8 2", "-3 -8", "-8 -3",
]


def _edit(src: str, old: str, new: str) -> str:
    assert src.count(old) == 1, f"the exam's own edit does not apply once: {old!r}"
    return src.replace(old, new)


def _sum_expected(args: str) -> str:
    return str(sum(int(x) for x in args.split()))


def _largest_expected(args: str) -> str:
    return str(max(int(x) for x in args.split()))


SUM_STRINGS = """public class Main {
    public static void main(String[] args) {
        String total = "";
        for (int i = 0; i < args.length; i++) {
            total += args[i];
        }
        System.out.println(total);
    }
}
"""

LARGEST_STRINGS = """public class Main {
    public static void main(String[] args) {
        String best = args[0];
        for (int i = 1; i < args.length; i++) {
            if (args[i].compareTo(best) > 0) {
                best = args[i];
            }
        }
        System.out.println(best);
    }
}
"""

# (id, source, hint words, what the student did, the probes it gets wrong)
# "hint words": the first failing item's hint must match; "wrong_on": checked against the real JVM
# in test_docker_the_exam_wrong_answers_are_wrong_exactly_where_the_table_says.
SUM_MUTANTS = [
    (
        "joins-the-text",
        SUM_STRINGS,
        r"parseInt|whole number|text|string|join|glue|side by side",
        "adds the arguments as text, so 1 2 3 prints 123",
    ),
    (
        "skips-the-first",
        _edit(SUM_REF, "int i = 0;", "int i = 1;"),
        r"first|every|all|each|start",
        "the loop starts at 1, so the first number is never added",
    ),
    (
        "skips-the-last",
        _edit(SUM_REF, "i < args.length;", "i < args.length - 1;"),
        r"last|every|all|each|end|stop",
        "the loop stops one short, so the last number is never added",
    ),
    (
        "prints-in-the-loop",
        _edit(
            SUM_REF,
            "total += Integer.parseInt(args[i]);\n        }\n        System.out.println(total);",
            "total += Integer.parseInt(args[i]);\n"
            "            System.out.println(total);\n        }",
        ),
        r"once|one line|only|just one|after the loop|end|running",
        "prints the running total on every round instead of one total at the end",
    ),
    (
        "first-digit-only",
        _edit(SUM_REF, "Integer.parseInt(args[i])", "args[i].charAt(0) - '0'"),
        r"digit|more than one|two digits|negative|minus|parseInt|whole number|whole",
        "takes the first character of each argument as the number",
    ),
    (
        "exactly-two-numbers",
        """public class Main {
    public static void main(String[] args) {
        System.out.println(Integer.parseInt(args[0]) + Integer.parseInt(args[1]));
    }
}
""",
        r"one|three|two|any|how many|every|all|each|length|more",
        "assumes exactly two arguments, so one crashes and three drop the third",
    ),
    (
        "never-prints",
        _edit(SUM_REF, "System.out.println(total);", "// total is ready"),
        r"print|show|nothing|output|println",
        "computes the sum and forgets to print it",
    ),
]

LARGEST_MUTANTS = [
    (
        "starts-at-zero",
        _edit(LARGEST_REF, "int best = numbers[0];", "int best = 0;"),
        r"negative|below zero|minus|less than 0|smaller than 0|all",
        "starts the best at 0, so a list of only negative numbers prints 0",
    ),
    (
        "skips-the-last",
        _edit(LARGEST_REF, "i < numbers.length;", "i < numbers.length - 1;"),
        r"last|every|all|each|end|stop",
        "the loop stops one short, so the last number is never looked at",
    ),
    (
        "skips-the-first",
        _edit(LARGEST_REF, "int best = numbers[0];", "int best = Integer.MIN_VALUE;"),
        r"first|every|all|each|start|begin",
        "the best starts at the smallest int and the loop starts at 1: the first number is skipped",
    ),
    (
        "returns-the-last",
        _edit(LARGEST_REF, "return best;", "return numbers[numbers.length - 1];"),
        r"last|largest|biggest|compare|every|all|each|not just",
        "returns the last number instead of the largest",
    ),
    (
        "returns-the-first",
        _edit(LARGEST_REF, "return best;", "return numbers[0];"),
        r"first|largest|biggest|compare|every|all|each|not just",
        "returns the first number instead of the largest",
    ),
    (
        "finds-the-smallest",
        _edit(LARGEST_REF, "numbers[i] > best", "numbers[i] < best"),
        r"largest|biggest|bigger|greater|more than|smallest|not the smallest",
        "the comparison points the wrong way: prints the smallest",
    ),
    (
        "compares-as-text",
        LARGEST_STRINGS,
        r"parseInt|whole number|number|text|string|alphabet|digit|10|9",
        "compares the arguments as text, so 9 is bigger than 10",
    ),
    (
        "exactly-two-numbers",
        _edit(
            LARGEST_REF,
            "System.out.println(largest(numbers));",
            "System.out.println(Math.max(numbers[0], numbers[1]));",
        ),
        r"one|three|two|any|how many|every|all|each|length|more|array",
        "compares exactly two arguments: one crashes and a third is never looked at",
    ),
    (
        "never-prints",
        _edit(LARGEST_REF, "System.out.println(largest(numbers));", "largest(numbers);"),
        r"print|show|nothing|output|println|return",
        "calls the method and forgets to print what it returns",
    ),
]


def test_the_probe_sets_are_closed_under_reversing_the_arguments():
    # catches: a probe set that cannot tell the first argument from the last (the general rule:
    # when the order of the arguments can matter, every case comes with its mirror image)
    for probes in (SUM_PROBES, LARGEST_PROBES):
        mirrored = {" ".join(reversed(p.split())) for p in probes}
        assert mirrored == set(probes), sorted(mirrored ^ set(probes))
        assert len(set(probes)) == len(probes)


def test_every_exam_wrong_answer_is_one_edit_of_a_reference_that_is_a_valid_program():
    # catches: a family that is written twice, or an exam edit that silently changed nothing
    for family in (SUM_MUTANTS, LARGEST_MUTANTS):
        assert len({m[0] for m in family}) == len(family), "duplicate family id"
        assert len({m[1] for m in family}) == len(family), "two families with one source"
        for _id, src, words, what in family:
            assert src not in (SUM_REF, LARGEST_REF), _id
            assert "class Main" in src and "static void main(String[] args)" in src, _id
            assert words and what, _id


def _run_probes(machine: str, label: str, source: str, probes: list[str]) -> dict[str, tuple]:
    """Compile `source` as the student in its own folder and run every probe through lf-javacheck
    (one JVM). Returns {probe: (rc, output)}; a program that does not compile fails the exam."""
    folder = f"/home/student/probe-{label}"
    _docker(
        "exec", machine, "su", "-", "student", "-c", f"rm -rf '{folder}' && mkdir -p '{folder}'"
    )
    _write_as_student(machine, f"{folder}/Main.java", source)
    _write_as_student(machine, f"{folder}/cases.txt", "\n".join(probes) + "\n")
    res = _docker(
        "exec", machine, "su", "-", "student", "-c",
        f"lf-javacheck '{folder}' Main '{folder}/cases.txt'", check=False, timeout=120,
    )
    lines = res.stdout.splitlines()
    assert lines and lines[0] == "C ok", f"exam source {label} does not compile:\n{res.stdout}"
    seen: dict[str, tuple] = {}
    for line in lines[1:]:
        parts = line.split(" ", 3)
        assert parts[0] == "X", line
        seen[probes[int(parts[1]) - 1]] = (int(parts[2]), parts[3] if len(parts) > 3 else "")
    assert sorted(seen) == sorted(probes), res.stdout
    return seen


def _wrong_probes(machine: str, label: str, source: str, probes: list[str], expected) -> set[str]:
    seen = _run_probes(machine, label, source, probes)
    return {p for p in probes if seen[p] != (0, expected(p))}


# Filled from a real run against the java image (the test below fails when a row drifts).
SUM_WRONG_ON: dict[str, set[str]] = {
    "joins-the-text": {
        "1 2 3", "3 2 1", "10 20 12", "12 20 10", "-5 8", "8 -5", "4 6", "6 4", "100 1 1 1",
        "1 1 1 100", "0 5", "5 0",
    },
    "skips-the-first": {
        "7", "1 2 3", "3 2 1", "10 20 12", "12 20 10", "-5 8", "8 -5", "4 6", "6 4",
        "100 1 1 1", "1 1 1 100", "5 0",
    },
    "skips-the-last": {
        "7", "1 2 3", "3 2 1", "10 20 12", "12 20 10", "-5 8", "8 -5", "4 6", "6 4",
        "100 1 1 1", "1 1 1 100", "0 5",
    },
    "prints-in-the-loop": {
        "1 2 3", "3 2 1", "10 20 12", "12 20 10", "-5 8", "8 -5", "4 6", "6 4", "100 1 1 1",
        "1 1 1 100", "0 5", "5 0",
    },
    "first-digit-only": {
        "10 20 12", "12 20 10", "-5 8", "8 -5", "100 1 1 1", "1 1 1 100",
    },
    "exactly-two-numbers": {
        "7", "1 2 3", "3 2 1", "10 20 12", "12 20 10", "100 1 1 1", "1 1 1 100",
    },
    "never-prints": {
        "7", "1 2 3", "3 2 1", "10 20 12", "12 20 10", "-5 8", "8 -5", "4 6", "6 4",
        "100 1 1 1", "1 1 1 100", "0 5", "5 0",
    },
}

LARGEST_WRONG_ON: dict[str, set[str]] = {
    "starts-at-zero": {
        "5", "9 3 4", "-5 -2 -9", "-9 -2 -5", "10 9", "100 25 7", "8 2", "-3 -8", "-8 -3",
    },
    "skips-the-last": {
        "4 3 9", "9 10", "7 25 100", "2 8", "-8 -3",
    },
    "skips-the-first": {
        "5", "9 3 4", "10 9", "100 25 7", "8 2", "-3 -8",
    },
    "returns-the-last": {
        "3 9 4", "4 9 3", "9 3 4", "-5 -2 -9", "-9 -2 -5", "10 9", "100 25 7", "8 2", "-3 -8",
    },
    "returns-the-first": {
        "3 9 4", "4 9 3", "4 3 9", "-5 -2 -9", "-9 -2 -5", "9 10", "7 25 100", "2 8", "-8 -3",
    },
    "finds-the-smallest": {
        "3 9 4", "4 9 3", "9 3 4", "4 3 9", "-5 -2 -9", "-9 -2 -5", "9 10", "10 9", "100 25 7",
        "7 25 100", "2 8", "8 2", "-3 -8", "-8 -3",
    },
    "compares-as-text": {
        "-5 -2 -9", "-9 -2 -5", "9 10", "10 9", "100 25 7", "7 25 100", "-3 -8", "-8 -3",
    },
    "exactly-two-numbers": {
        "5", "4 3 9", "7 25 100",
    },
    "never-prints": {
        "5", "3 9 4", "4 9 3", "9 3 4", "4 3 9", "-5 -2 -9", "-9 -2 -5", "9 10", "10 9",
        "100 25 7", "7 25 100", "2 8", "8 2", "-3 -8", "-8 -3",
    },
}


@pytest.mark.docker
def test_docker_the_exam_wrong_answers_are_wrong_exactly_where_the_table_says(machine):
    # catches: an exam whose own wrong answer is right (it would pass a check that is too weak
    # for nothing), and a reference that is wrong
    for refs, probes, expected, table, family, label in (
        (SUM_REF, SUM_PROBES, _sum_expected, SUM_WRONG_ON, SUM_MUTANTS, "sum"),
        (LARGEST_REF, LARGEST_PROBES, _largest_expected, LARGEST_WRONG_ON, LARGEST_MUTANTS, "max"),
    ):
        assert _wrong_probes(machine, f"{label}-ref", refs, probes, expected) == set(), label
        assert sorted(table) == sorted(m[0] for m in family), f"{label}: WRONG_ON rows"
        for fid, src, _words, what in family:
            got = _wrong_probes(machine, f"{label}-{fid}", src, probes, expected)
            assert got == table[fid], f"{label} {fid} ({what}): wrong on {sorted(got)}"
            assert got, f"{label} {fid} is not wrong anywhere"


def _first_failure(res, parsed):
    failed = [(n, i) for n, i in sorted(parsed.items.items()) if not i.passed]
    assert failed, f"no FAIL <n> line:\n{res.stdout}"
    return failed[0]


def _run_family(machine, tid, fid, source, words, what):
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    path = f"/home/student/{TASK_FILE[tid]}"
    _write_as_student(machine, path, source)
    _assert_compiles(machine, path)
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, f"{fid} ({what})")
    n, item = _first_failure(res, parsed)
    assert n >= 3, f"{fid} ({what}) failed item {n}: it compiles and runs, so items 1-2 pass"
    assert re.search(r"\d", item.hint), f"{fid}: the hint names no concrete value: {item.hint!r}"
    assert re.search(words, item.hint, re.I), (
        f"{fid} ({what}): the hint of item {n} does not speak about the mistake "
        f"(want /{words}/): {item.hint!r}"
    )


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, source, words, what", SUM_MUTANTS, ids=[m[0] for m in SUM_MUTANTS]
)
def test_docker_a_wrong_sum_args_answer_fails_a_behaviour_item_with_a_hint_about_it(
    machine, fid, source, words, what
):
    # catches: the family in SUM_MUTANTS (text joined, first or last argument skipped, a total
    # printed every round, the first digit only, exactly two numbers, nothing printed): each
    # compiles, runs, and must fail item 3 or later with a hint that names the mistake
    _run_family(machine, "02-sum-args", fid, source, words, what)


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, source, words, what", LARGEST_MUTANTS, ids=[m[0] for m in LARGEST_MUTANTS]
)
def test_docker_a_wrong_largest_answer_fails_a_behaviour_item_with_a_hint_about_it(
    machine, fid, source, words, what
):
    # catches: the family in LARGEST_MUTANTS (best starts at 0, first or last number skipped,
    # first or last returned, the smallest found, numbers compared as text, exactly two numbers,
    # a returned value never printed)
    _run_family(machine, "04-largest", fid, source, words, what)


# ================================================================ round 1: more than three numbers

# Round-1 review of the lab: both checks passed answers that handle up to three numbers, because
# no check case had more than three numbers and every case was printed in the checklist. The cases
# below pin the fix: a case of five or more numbers that the checklist does not show (java-2's
# 02-fizz checks a case its checklist does not print in the same way), wrong answers that only look
# at three numbers or that know the checklist by heart, and output with more than the number in it.

# Every input the checklist of each task prints (read off lab.yaml): a "switch" answer knows these.
SUM_CHECKLIST_CASES = {"1 2 3": 6, "5 0": 5, "0 5": 5, "7": 7, "10 20 12": 42, "-5 8": 3}
LARGEST_CHECKLIST_CASES = {
    "3 9 4": 9, "9 10 4": 10, "-5 -2 -9": -2, "9 3 4": 9, "5": 5, "4 3 9": 9, "7 25 100": 100,
}
# Beyond three numbers (the first two of each are the review's own examples).
SUM_MORE_PROBES = [
    "4 1 2 3 5", "5 3 2 1 4", "1 2 3 4", "4 3 2 1", "10 20 30 40 50 60", "-1 -2 -3 -4 -5 9",
]
LARGEST_MORE_PROBES = [
    "1 8 2 3 4", "4 3 2 8 1", "1 9 2 3", "1 2 3 9", "9 2 3 1", "5 4 3 2 1", "1 2 3 4 5 6 7",
]

SUM_THREE_MUTANTS = [
    (
        "sums-the-first-three",
        _edit(SUM_REF, "i < args.length;", "i < Math.min(3, args.length);"),
        r"one|three|two|any|how many|every|all|each|length|more|ten|five|fixed|amount",
        "adds args[0] to args[2] only, so Main 1 2 3 4 prints 6",
    ),
    (
        "knows-the-checklist",
        """public class Main {
    public static void main(String[] args) {
        switch (String.join(" ", args)) {
            case "1 2 3": System.out.println(6); break;
            case "5 0": System.out.println(5); break;
            case "0 5": System.out.println(5); break;
            case "7": System.out.println(7); break;
            case "10 20 12": System.out.println(42); break;
            case "-5 8": System.out.println(3); break;
            default: System.out.println(0);
        }
    }
}
""",
        r"one|three|two|any|how many|every|all|each|length|more|ten|five|fixed|amount|loop",
        "switches on the inputs that the checklist prints and prints 0 for any other input",
    ),
]

LARGEST_THREE_MUTANTS = [
    (
        "ends-and-middle-only",
        _edit(
            LARGEST_REF,
            "System.out.println(largest(numbers));",
            "System.out.println(Math.max(numbers[0], "
            "Math.max(numbers[numbers.length / 2], numbers[numbers.length - 1])));",
        ),
        r"one|three|two|any|how many|every|all|each|length|more|ten|five|fixed|amount|array",
        "takes the largest of the first, the middle and the last number: Main 1 9 2 3 prints 3",
    ),
    (
        "compares-the-first-three",
        _edit(LARGEST_REF, "i < numbers.length;", "i < Math.min(3, numbers.length);"),
        r"one|three|two|any|how many|every|all|each|length|more|ten|five|fixed|amount|array",
        "looks at the first three numbers only, so Main 1 2 3 9 prints 3",
    ),
    (
        "knows-the-checklist",
        """public class Main {
    public static void main(String[] args) {
        switch (String.join(" ", args)) {
            case "3 9 4": System.out.println(9); break;
            case "9 10 4": System.out.println(10); break;
            case "-5 -2 -9": System.out.println(-2); break;
            case "9 3 4": System.out.println(9); break;
            case "5": System.out.println(5); break;
            case "4 3 9": System.out.println(9); break;
            case "7 25 100": System.out.println(100); break;
            default: System.out.println(0);
        }
    }
}
""",
        r"one|three|two|any|how many|every|all|each|length|more|ten|five|fixed|amount|array|loop",
        "switches on the inputs that the checklist prints and prints 0 for any other input",
    ),
]


def test_the_three_number_wrong_answers_are_valid_single_edits_of_the_references():
    # catches: an exam edit that silently changed nothing, or two families with one source
    for family, refs in ((SUM_THREE_MUTANTS, SUM_REF), (LARGEST_THREE_MUTANTS, LARGEST_REF)):
        assert len({m[0] for m in family}) == len(family), "duplicate family id"
        assert len({m[1] for m in family}) == len(family), "two families with one source"
        for _id, src, words, what in family:
            assert src != refs and "class Main" in src, _id
            assert "static void main(String[] args)" in src and words and what, _id


def _check_cases(tid: str) -> list[str]:
    """The inputs that check.sh hands to lf-javacheck: the words after `printf "%s\\n"` up to the
    redirect into the cases file, one case per word (a quoted word may hold several numbers)."""
    import shlex

    body = text(tdir(tid) / "check.sh")
    found = re.findall(r'printf\s+"%s\\n"\s+(.*?)\s*>\s*"\$f"', body, flags=re.S)
    assert found, f"{tid}: check.sh has no `printf \"%s\\n\" <cases> > \"$f\"` line with its cases"
    cases: list[str] = []
    for segment in found:
        cases += shlex.split(segment)
    assert cases, f"{tid}: check.sh lists no case"
    return cases


def _shown_in_checklist(tid: str, case: str) -> bool:
    item = next(t for t in lab_data()["tasks"] if t["id"] == tid)
    shown = " ".join(f"{e['en']} {e['he']}" for e in item["checklist"])
    return bool(re.search(rf"Main {re.escape(case)}(?![\d-])", shown))


@pytest.mark.parametrize("tid", list(TASK_FILE))
def test_each_check_runs_at_least_one_case_of_five_or_more_numbers(tid):
    # catches: a check whose longest case has three numbers (review round 1: a sum of args[0..2]
    # and a largest of the first three passed every item); e.g. sum 4 1 2 3 5 -> 15
    cases = _check_cases(tid)
    longest = max(len(c.split()) for c in cases)
    assert longest >= 5, f"{tid}: the longest case of check.sh has {longest} numbers: {cases}"


@pytest.mark.parametrize("tid", list(TASK_FILE))
def test_each_check_holds_an_any_amount_case_that_the_checklist_does_not_show(tid):
    # catches: a check whose every case is printed in the checklist, so a student can answer the
    # checklist by heart (the "switch" answer); a hidden case of five or more numbers makes the
    # claim "any amount of numbers works" true (java-2's 02-fizz keeps such a case)
    hidden = [
        c for c in _check_cases(tid)
        if len(c.split()) >= 5 and not _shown_in_checklist(tid, c)
    ]
    assert hidden, f"{tid}: every case of five or more numbers is printed in the checklist"


def _run_hidden_family(machine, tid, fid, source, words, what):
    """Like _run_family, for answers that are right on the checklist's own inputs: the failure
    comes from an item that is not about any shown input, so the hint may name no digit."""
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    path = f"/home/student/{TASK_FILE[tid]}"
    _write_as_student(machine, path, source)
    _assert_compiles(machine, path)
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, f"{fid} ({what})")
    n, item = _first_failure(res, parsed)
    assert n >= 3, f"{fid} ({what}) failed item {n}: it compiles and runs, so items 1-2 pass"
    assert re.search(words, item.hint, re.I), (
        f"{fid} ({what}): the hint of item {n} does not speak about the mistake "
        f"(want /{words}/): {item.hint!r}"
    )


@pytest.mark.docker
def test_docker_the_exactly_three_number_answers_are_right_on_the_checklist_and_wrong_beyond(
    machine,
):
    # catches: an exam wrong answer that is not what it claims: it must be right on every input
    # the checklist prints (so the old checks passed it) and wrong on a longer one
    for label, ref, family, shown, more, expected in (
        ("sum", SUM_REF, SUM_THREE_MUTANTS, SUM_CHECKLIST_CASES, SUM_MORE_PROBES, _sum_expected),
        (
            "max", LARGEST_REF, LARGEST_THREE_MUTANTS, LARGEST_CHECKLIST_CASES,
            LARGEST_MORE_PROBES, _largest_expected,
        ),
    ):
        probes = list(shown) + more
        assert _wrong_probes(machine, f"{label}-ref3", ref, probes, expected) == set(), label
        assert all(str(v) == expected(k) for k, v in shown.items()), f"{label}: exam table"
        for fid, src, _words, what in family:
            wrong = _wrong_probes(machine, f"{label}-{fid}", src, probes, expected)
            assert not wrong & set(shown), f"{label} {fid} is wrong on a checklist input: {wrong}"
            assert wrong, f"{label} {fid} ({what}) is not wrong on any longer input"


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, source, words, what", SUM_THREE_MUTANTS, ids=[m[0] for m in SUM_THREE_MUTANTS]
)
def test_docker_a_sum_that_handles_only_three_numbers_fails_a_behaviour_item(
    machine, fid, source, words, what
):
    # catches: the "exactly three numbers" family for 02-sum-args (args[0..2] only; the
    # checklist's own inputs by heart): each is right on every input the checklist prints
    _run_hidden_family(machine, "02-sum-args", fid, source, words, what)


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, source, words, what", LARGEST_THREE_MUTANTS, ids=[m[0] for m in LARGEST_THREE_MUTANTS]
)
def test_docker_a_largest_that_handles_only_three_numbers_fails_a_behaviour_item(
    machine, fid, source, words, what
):
    # catches: the "exactly three numbers" family for 04-largest (first, middle and last only;
    # the first three only; the checklist's own inputs by heart)
    _run_hidden_family(machine, "04-largest", fid, source, words, what)


# (task, id, source, what the student did)
EXTRA_WORDS = [
    (
        "02-sum-args", "total-label",
        _edit(SUM_REF, "System.out.println(total);", 'System.out.println("Total: " + total);'),
        "prints `Total: 6` instead of the number",
    ),
    (
        "02-sum-args", "sentence",
        _edit(SUM_REF, "System.out.println(total);", 'System.out.println("The sum is " + total);'),
        "prints a sentence around the number",
    ),
    (
        "02-sum-args", "number-every-round",
        _edit(
            SUM_REF,
            "total += Integer.parseInt(args[i]);",
            "total += Integer.parseInt(args[i]);\n            System.out.println(args[i]);",
        ),
        "prints every number on its own round, then the total",
    ),
    (
        "04-largest", "largest-label",
        _edit(
            LARGEST_REF,
            "System.out.println(largest(numbers));",
            'System.out.println("The largest is " + largest(numbers));',
        ),
        "prints `The largest is 9` instead of the number",
    ),
    (
        "04-largest", "value-every-round",
        _edit(
            LARGEST_REF,
            "numbers[i] = Integer.parseInt(args[i]);",
            "numbers[i] = Integer.parseInt(args[i]);\n            System.out.println(numbers[i]);",
        ),
        "prints every number while it fills the array, then the largest",
    ),
]


def test_the_extra_words_answers_are_edits_of_the_references():
    # catches: an exam edit that silently changed nothing
    assert len({m[:2] for m in EXTRA_WORDS}) == len(EXTRA_WORDS)
    for tid, _fid, src, what in EXTRA_WORDS:
        assert src not in (SUM_REF, LARGEST_REF) and what and tid in TASK_FILE


@pytest.mark.docker
@pytest.mark.parametrize(
    "tid, fid, source, what", EXTRA_WORDS, ids=[f"{m[0]}-{m[1]}" for m in EXTRA_WORDS]
)
def test_docker_output_with_extra_words_fails_with_a_hint_to_print_only_the_number(
    machine, tid, fid, source, what
):
    # catches: a check that blames the loop or the starting value when the number is right but
    # the output carries more than the number (`Total: 6`, `The largest is 9`, a value printed
    # every round); the hint must say to print only the number, on one line
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    path = f"/home/student/{TASK_FILE[tid]}"
    _write_as_student(machine, path, source)
    _assert_compiles(machine, path)
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, f"{fid} ({what})")
    n, item = _first_failure(res, parsed)
    assert n >= 3, f"{fid} ({what}) failed item {n}: it compiles and runs, so items 1-2 pass"
    hint = item.hint.lower()
    # "only" must sit in a sentence about printing (a hint that says "returning only the first
    # number" is about another mistake)
    verb = r"(?:print|output|show|write|say)\w*"
    about_output = re.search(rf"{verb}[^.]{{0,40}}\bonly\b|\bonly\b[^.]{{0,40}}\b{verb}", hint)
    assert about_output and re.search(r"number|line", hint), (
        f"{fid} ({what}): the hint of item {n} must say to print only the number on one line: "
        f"{item.hint!r}"
    )


@pytest.mark.docker
def test_docker_the_untouched_sum_starter_does_not_tick_the_output_items(machine):
    # catches: a check that gives green ticks to a starter that prints 0 (review round 1: items
    # 3-5 ticked for work that was not done); the ticks of items 3-5 are about a real total
    assert _as_root(machine, tdir("02-sum-args") / "setup.sh").returncode == 0
    res, parsed = _check(machine, "02-sum-args")
    _assert_failed_with_a_helpful_item(res, parsed, "the untouched sum starter")
    for n in (3, 4, 5):
        got = parsed.items.get(n)
        assert got is None or not got.passed, f"item {n} is ticked for the untouched starter:\n" + (
            res.stdout
        )
    assert "PASS 3" not in res.stdout, res.stdout
