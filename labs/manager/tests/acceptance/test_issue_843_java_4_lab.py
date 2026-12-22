"""Acceptance tests for issue #843: the java-4 lab (Classes and objects).

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 7 lab 4 (fields,
constructors, `this`, encapsulation, `static`, `toString`) and section 6 P3 (theory, hints, "Why it
works", the six style rules) and P5 (checks with lf-javacheck, under 15 s); plan
docs/superpowers/plans/2026-12-07-java-course.md tasks 11-24 (java-4 is task 12).

Contract fixed by this exam (the content author follows it)
-----------------------------------------------------------
1. Folder `labs/content/java/java-4/` with `lab.yaml` (`id: java-4`, `course: java`, `image: java`,
   `module: 2`, `lesson: 4`, en and he title and description, no internet, no sudo), `theory.en.md`
   and `theory.he.md`. Five tasks, in this order and with these ids (folder names under `tasks/`
   for the hands-on ones):

       01-this-quiz           quiz       a constructor parameter named like a field (`this`)
       02-book                hands-on   ~/book/Book.java   (+ the given ~/book/Main.java)
       03-static-quiz         quiz       `static` (a counter shared by all objects; says "static")
       04-ticket              hands-on   ~/ticket/Ticket.java (+ the given ~/ticket/Main.java)
       05-encapsulation-quiz  quiz       `private` and a getter (says "private" or "encapsulation")

2. The student edits one class file; `Main.java` of each task is GIVEN by `setup.sh` and the check
   runs the student's folder through `lf-javacheck` (every `*.java` of the folder, class `Main`).
   The starter `Main.java` is exactly the exam's `BOOK_MAIN` / `TICKET_MAIN` below, so the
   exam's reference classes (and any correct class that keeps these names) must pass every
   item. The starter class compiles, so an untouched task fails an item from 3 on.
   `02-book`: `Book(String title, int pages)`, private fields, `getTitle()`, `getPages()`,
   `toString()` returning `<title> (<pages> pages)`. `java Main Dune 412` prints three lines:
   `Dune (412 pages)`, `Dune`, `412`. `04-ticket`: `Ticket(String owner)`, a private static
   counter that starts at 1 and gives each new ticket its own number, `toString()` returning
   `Ticket #<number> for <owner>`. `java Main Dana Omer Noa` prints `Ticket #1 for Dana`,
   `Ticket #2 for Omer`, `Ticket #3 for Noa` (the counter starts again for every run of `Main`).
   The task text shows exactly these examples (`java Main Dune 412` with its three lines,
   `java Main Dana Omer Noa` with its three lines) and the check holds hidden cases it does not
   show: titles and owners that are not in the text, a page count of one or two digits, and
   a list of five or more owners.
3. Checklist of each hands-on task (en and he, 4 items or more): item 1 says the file
   (`book/Book.java`, `ticket/Ticket.java`) exists, item 2 says it compiles and finishes, the
   items from 3 on are the behaviour. A wrong-but-compiling answer passes items 1 and 2 and fails
   an item from 3 on. A check script stops at its first failing item, so the items are ordered so
   that each family of wrong answers trips its own.
4. The hint of a failing item about a VALUE (a wrong line of output) names the failing case the way
   the checklist does, as `Main <arguments>` (for example `Main Dune 412 should print ...`), and
   only cases that failed: a hint that talks about a case the answer gets right is a wrong hint.
   Items about the SHAPE of the class (private fields, no `static` field where each object needs its
   own) name the idea in plain words (`private`, `static`).
5. Every hands-on task folder `tasks/<id>/` has `task`, `hint` and `solution` texts in en and he,
   and `setup.sh`, `check.sh`, `solution.sh` (LF endings, shebang, 100755 in git). Each solution
   text ends with a section titled "Why it works". A hint never contains a line of the answer.
6. `check.sh` runs the student's code through `lf-javacheck` as `student`
   (`su student -s /bin/sh -c ...`), puts its cases in the line
   `printf "%s\\n" "<args>" "<args>" ... > "$f"` (the same shape as java-3's checks), prints
   `PASS <n>` / `FAIL <n> <plain hint>` for every item and exits 0 only when all pass. Shape items
   (private, static) may use a second small program the check writes itself.
7. The wrong-but-compiling answers are written out in this exam, by family (`BOOK_MUTANTS`,
   `TICKET_MUTANTS`): each is the reference with ONE plausible mistake; the exam verifies against
   the real JVM that each is wrong exactly where its table says. Generic mutants (an empty `main`,
   a `main` that prints `0`, loop bounds moved, loops that end early, a broken brace) must fail too.
8. The behaviour items are judged with the GIVEN `Main.java`, never with a `Main.java` the student
   changed (the task says "edit only the class file"). A student whose `Main.java` differs in
   behaviour from the given one fails: the check prints `FAIL <n> <hint>` (n from 2 on) whose hint
   names `Main.java`, says it was changed (changed, edited, differs) and says how to get it back
   (put it back, restore, as it was, original). Examples this exam writes out (`CHANGED_MAIN`):
   the untouched starter `Ticket.java` with a `Main.java` that prints `Ticket #<n> for <name>`
   itself; a `Ticket` with only a private final owner and a getter and the numbering in `Main`;
   a `Book` without `toString` with a `Main.java` that prints the getters in the `toString`
   wording; a correct class with a `Main.java` that constructs its objects differently. Putting
   the given `Main.java` back (with the right class) must pass every item again. Plainer hints
   (not blocking): `04-ticket` with no `toString` (output `Ticket@...`) says `toString`; a `static`
   owner (every line the same owner) says `static`; a counter reset to 1 in the constructor says
   `reset`.
9. Each check finishes in under 15 s at 384 MB and 1 CPU in the real `lf-lab-java` image, alone and
   with six such containers running the same check at the same time (the CI capacity setup).

The docker cases carry `@pytest.mark.docker` (CI only). They build `lf-lab-java:exam` from
`labs/images/java` (or use the image named in `LF_LAB_JAVA_IMAGE`).
"""

from __future__ import annotations

import json
import os
import re
import shlex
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
LAB_DIR = CONTENT_ROOT / "java" / "java-4"
JAVA_DIR = REPO_ROOT / "labs" / "images" / "java"
LAB_ID = "java-4"
EXAM_TAG = "lf-lab-java:exam"
BUILD_CAPS = (540, 300)  # attempt 1; one retry only after a timeout (D250 amendment 1)
HEBREW = re.compile("[֐-׿]")
MISSING = "<lab java-4 is missing>"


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
    assert tid != MISSING, "labs/content/java/java-4/lab.yaml is missing (the lab is not written)"
    return LAB_DIR / "tasks" / tid


def md_files() -> list[Path]:
    assert LAB_DIR.is_dir(), "labs/content/java/java-4/ is missing"
    return sorted(LAB_DIR.rglob("*.md"))


# ================================================================ the lab content


def test_the_lab_folder_has_the_course_image_module_and_lesson_the_issue_names():
    # catches: a lab left in the default course, a term image (no JDK, no lf-javacheck), a lab in
    # the wrong place of the syllabus (module 2, lesson 4)
    data = lab_data()
    assert data["id"] == LAB_ID
    assert data["course"] == "java"
    assert data["image"] == "java"
    assert (data["module"], data["lesson"]) == (2, 4)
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
    errors = {k: v for k, v in result.errors.items() if "java-4" in k.split("/")}
    assert not errors, errors
    assert LAB_ID in result.labs, sorted(result.labs)
    lab = result.labs[LAB_ID]
    assert (lab.course, lab.image, lab.module, lab.lesson) == ("java", "java", 2, 4)
    assert lab.has_theory
    assert lab.path.name == "java-4"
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
    ("01-this-quiz", "quiz"),
    ("02-book", "hands-on"),
    ("03-static-quiz", "quiz"),
    ("04-ticket", "hands-on"),
    ("05-encapsulation-quiz", "quiz"),
]
TASK_DIR = {"02-book": "book", "04-ticket": "ticket"}
TASK_FILE = {"02-book": "book/Book.java", "04-ticket": "ticket/Ticket.java"}
QUIZ_TOPIC = {
    "01-this-quiz": r"\bthis\b",
    "03-static-quiz": r"\bstatic\b",
    "05-encapsulation-quiz": r"\bprivate\b|encapsulat",
}


def test_the_tasks_are_the_five_the_contract_names_in_order():
    # catches: tasks that drift from the contract at the top of this file: the exam's wrong
    # answers (written for 02-book and 04-ticket) would then test nothing
    tasks = [(t["id"], t["kind"]) for t in lab_data()["tasks"]]
    assert tasks == PINNED, tasks


def test_each_quiz_asks_about_its_point_of_the_lesson():
    # catches: spec section 7 lab 4 names `this`, `static` and encapsulation; a quiz that asks
    # about something else leaves a point of the lesson untested
    by_id = {t["id"]: t for t in lab_data()["tasks"]}
    for tid, pattern in QUIZ_TOPIC.items():
        quiz = by_id[tid]
        shown = str(quiz["question"]["en"]) + " " + " ".join(str(o["en"]) for o in quiz["options"])
        assert re.search(pattern, shown, re.I), f"{tid}: the quiz never says /{pattern}/"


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


def test_the_book_solution_has_private_fields_a_this_constructor_getters_and_to_string():
    # catches: a lesson on classes whose answer skips the idea: fields kept private, `this.` in the
    # constructor, a getter, an overridden toString
    src = _solution_source("02-book")
    assert "book/Book.java" in src and re.search(r"\bclass\s+Book\b", src)
    assert re.search(r"\bprivate\s+(?:final\s+)?String\s+title\b", src), "title is not private"
    assert re.search(r"\bprivate\s+(?:final\s+)?int\s+pages\b", src), "pages is not private"
    assert "this.title" in src and "this.pages" in src, "the constructor never uses this."
    assert re.search(r"\bgetTitle\s*\(\s*\)", src) and re.search(r"\bgetPages\s*\(\s*\)", src)
    assert re.search(r"\bString\s+toString\s*\(\s*\)", src), "no toString"


def test_the_ticket_solution_has_a_private_static_counter_and_this():
    # catches: a task about `static` whose answer never declares a static field
    src = _solution_source("04-ticket")
    assert "ticket/Ticket.java" in src and re.search(r"\bclass\s+Ticket\b", src)
    assert re.search(r"\bprivate\s+static\s+int\b", src), "no private static int counter"
    assert "this.owner" in src, "the constructor never uses this."
    assert re.search(r"\bString\s+toString\s*\(\s*\)", src), "no toString"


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
    # catches: a lesson that skips a point of the spec table (fields, constructors, this,
    # encapsulation, static, toString) or its classic mistake (forgetting `this.`, so the field
    # keeps its default value)
    en = text(LAB_DIR / "theory.en.md")
    low = en.lower()
    for word in (
        "class", "object", "field", "constructor", "this", "private", "getter", "static",
        "tostring", "new",
    ):
        assert word in low, f"theory.en.md never mentions {word}"
    for code in ("this.", "private ", "static ", "toString()", "new "):
        assert code in en, f"theory.en.md never shows {code!r} in code"
    assert re.search(r"\bnull\b|default value|\bzero\b|\b0\b", low), (
        "theory.en.md never says what a field holds when the constructor forgets `this.`"
    )
    assert re.search(r"shadow|same name|hides|hide the field", low), (
        "theory.en.md never explains that a parameter with the name of a field hides the field"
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


def _first_failure(res, parsed):
    failed = [(n, i) for n, i in sorted(parsed.items.items()) if not i.passed]
    assert failed, f"no FAIL <n> line:\n{res.stdout}"
    return failed[0]


def _write_as_student(machine: str, path: str, body: str) -> None:
    res = _docker(
        "exec", "-i", machine, "su", "-", "student", "-c", f"cat > '{path}'",
        check=False, stdin=body,
    )
    assert res.returncode == 0, res.stderr


def _assert_compiles(machine: str, path: str) -> None:
    out = f"/tmp/m-{uuid.uuid4().hex[:8]}"
    compiled = _docker(
        "exec", machine, "su", "-", "student", "-c",
        f"javac -d {out} -sourcepath '{os.path.dirname(path)}' '{path}'",
        check=False, timeout=120,
    )
    assert compiled.returncode == 0, f"exam mutant does not compile: {compiled.stderr}"


@pytest.mark.docker
@pytest.mark.parametrize("tid", hands_on_ids())
def test_docker_untouched_task_fails_its_check_with_a_helpful_item(machine, tid):
    # catches: a check that passes without any work, one that fails with no hint, a starter that
    # does not compile (the student starts from a program that runs)
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, "the untouched task")
    n, _item = _first_failure(res, parsed)
    assert n >= 3, f"the untouched starter failed item {n}: it must compile\n{res.stdout}"
    assert parsed.items[1].passed and parsed.items[2].passed, res.stdout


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


# ================================================================ generic mutants (docker)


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


def _mutants(machine: str, tid: str, body: str | None) -> None:
    """Solve the task, then rewrite every main body (None: break the syntax). A rewritten
    file must still compile (for None nothing is compiled: the syntax is broken)."""

    def rewrite(src: str) -> str:
        if body is None:
            return src.rstrip().rsplit("}", 1)[0] + "\n"
        return _mutate(src, body)

    changed = _solve_and_rewrite(machine, tid, rewrite)
    assert changed, (
        "no `static void main(...) {` in the files of the task: the checks must run the student's "
        "main through lf-javacheck, so the starter Main.java must have one"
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
    assert ids != [MISSING], "labs/content/java/java-4/lab.yaml is missing (the lab is not written)"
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
    assert applied, f"the mutant {name} applies to no hands-on task of the lab"


def test_the_starter_files_use_loops_so_the_mutants_apply():
    # catches: a lab whose hands-on tasks never have a counted loop or a braced loop body that the
    # generic mutants can break (the given Main.java of 04-ticket loops over args)
    sources = {
        tid: text(tdir(tid) / "setup.sh") + text(tdir(tid) / "solution.sh")
        for tid in hands_on_ids()
    }
    assert sources, "no hands-on task"
    for name, mutate in MUTATORS.items():
        assert any(mutate(src) != src for src in sources.values()), (
            f"no setup.sh or solution.sh can be mutated by {name}: the starter Main.java of "
            "04-ticket must have a counted `for` with a < <= > >= bound and a braced body"
        )


@pytest.mark.docker
@pytest.mark.parametrize("tid", hands_on_ids())
def test_docker_an_answer_that_does_not_compile_fails_with_a_plain_item(machine, tid):
    # catches: a compile error shown as a raw javac or JVM stack (spec P5: the first error in
    # plain words, as a failed item), or a check that passes a file that does not build
    _mutants(machine, tid, None)
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, "the solution with a missing brace")


# ================================================================ the exam's own references

BOOK_REF = """public class Book {
    private String title;
    private int pages;

    public Book(String title, int pages) {
        this.title = title;
        this.pages = pages;
    }

    public String getTitle() {
        return title;
    }

    public int getPages() {
        return pages;
    }

    @Override
    public String toString() {
        return title + " (" + pages + " pages)";
    }
}
"""

BOOK_MAIN = """public class Main {
    public static void main(String[] args) {
        Book book = new Book(args[0], Integer.parseInt(args[1]));
        System.out.println(book);
        System.out.println(book.getTitle());
        System.out.println(book.getPages());
    }
}
"""

TICKET_REF = """public class Ticket {
    private static int next = 1;
    private final int number;
    private final String owner;

    public Ticket(String owner) {
        this.owner = owner;
        this.number = next;
        next++;
    }

    @Override
    public String toString() {
        return "Ticket #" + number + " for " + owner;
    }
}
"""

TICKET_MAIN = """public class Main {
    public static void main(String[] args) {
        Ticket[] tickets = new Ticket[args.length];
        for (int i = 0; i < args.length; i++) {
            tickets[i] = new Ticket(args[i]);
        }
        for (int i = 0; i < args.length; i++) {
            System.out.println(tickets[i]);
        }
    }
}
"""

# Correct answers written differently: they must pass every item (a check that only knows the
# reference's spelling is a wrong check).
BOOK_ALT = """public class Book {
    private final String title;
    private final int pages;

    public Book(String title, int pages) {
        this.title = title;
        this.pages = pages;
    }

    public String getTitle() {
        return this.title;
    }

    public int getPages() {
        return this.pages;
    }

    @Override
    public String toString() {
        return String.format("%s (%d pages)", this.title, this.pages);
    }
}
"""

TICKET_ALT = """public class Ticket {
    private static int issued = 0;
    private final int number;
    private final String owner;

    public Ticket(String owner) {
        issued++;
        this.number = issued;
        this.owner = owner;
    }

    public int getNumber() {
        return number;
    }

    @Override
    public String toString() {
        return "Ticket #" + this.number + " for " + this.owner;
    }
}
"""

# task -> (class file, reference class, given Main, an alternative correct class)
REFS = {
    "02-book": ("Book.java", BOOK_REF, BOOK_MAIN, BOOK_ALT),
    "04-ticket": ("Ticket.java", TICKET_REF, TICKET_MAIN, TICKET_ALT),
}


def _book_expected(case: str) -> str:
    title, pages = case.split()
    return f"{title} ({pages} pages)|{title}|{pages}"


def _ticket_expected(case: str) -> str:
    return "|".join(f"Ticket #{i} for {name}" for i, name in enumerate(case.split(), start=1))


EXPECTED = {"02-book": _book_expected, "04-ticket": _ticket_expected}

# Probe inputs: one case per line. They are the exam's own evidence that each wrong answer below
# is wrong where its table says; the lab's checks choose their own cases. The ticket set is closed
# under reversing the owners, so a mistake about the first or the last ticket shows.
BOOK_PROBES = [
    "Dune 412", "Emma 250", "Ulysses 730", "Hobbit 95", "Gatsby 1000", "Ab 7", "Q 1",
    "Heidi 100", "Heidi 99",
]
TICKET_PROBES = [
    "Yael", "Dana Omer Noa", "Noa Omer Dana", "Ron Gal Tal Eli Mia", "Mia Eli Tal Gal Ron",
    "Dana Omer", "Omer Dana", "Ben Ben",
]
PROBES = {"02-book": BOOK_PROBES, "04-ticket": TICKET_PROBES}


def test_the_probe_sets_and_the_expected_outputs_are_sound():
    # catches: a probe set that cannot tell the first ticket from the last, and an expected-output
    # model that disagrees with the contract's own examples
    mirrored = {" ".join(reversed(p.split())) for p in TICKET_PROBES}
    assert mirrored == set(TICKET_PROBES), sorted(mirrored ^ set(TICKET_PROBES))
    assert len(set(BOOK_PROBES)) == len(BOOK_PROBES)
    assert len(set(TICKET_PROBES)) == len(TICKET_PROBES)
    assert _book_expected("Dune 412") == "Dune (412 pages)|Dune|412"
    assert _ticket_expected("Dana Omer Noa") == (
        "Ticket #1 for Dana|Ticket #2 for Omer|Ticket #3 for Noa"
    )


def _edits(src: str, pairs: list[tuple[str, str]]) -> str:
    for old, new in pairs:
        assert src.count(old) == 1, f"the exam's own edit does not apply once: {old!r}"
        src = src.replace(old, new)
    return src


def _edit(src: str, old: str, new: str) -> str:
    return _edits(src, [(old, new)])


# The shape probes: run the class beside a small program that reads its fields with reflection and
# makes TWO objects (a `static` field where each object needs its own shows there, and a field
# that is not private shows in the modifiers). `Probe` is the main class of one case.
BOOK_SHAPE = """import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class Probe {
    public static void main(String[] args) {
        List<String> out = new ArrayList<>();
        for (Field f : Book.class.getDeclaredFields()) {
            int m = f.getModifiers();
            out.add(f.getName() + ":" + (Modifier.isPrivate(m) ? "private" : "open")
                + ":" + (Modifier.isStatic(m) ? "static" : "own"));
        }
        Collections.sort(out);
        System.out.println(String.join(",", out));
        Book a = new Book("A", 1);
        Book b = new Book("B", 2);
        System.out.println(a.getTitle() + a.getPages() + b.getTitle() + b.getPages());
    }
}
"""

TICKET_SHAPE = BOOK_SHAPE.replace("Book.class", "Ticket.class").replace(
    'Book a = new Book("A", 1);\n        Book b = new Book("B", 2);\n'
    "        System.out.println(a.getTitle() + a.getPages() + b.getTitle() + b.getPages());",
    'Ticket a = new Ticket("A");\n        Ticket b = new Ticket("B");\n'
    "        System.out.println(a + \",\" + b);",
)
SHAPES = {"02-book": BOOK_SHAPE, "04-ticket": TICKET_SHAPE}
SHAPE_REF = {
    "02-book": "pages:private:own,title:private:own|A1B2",
    "04-ticket": "next:private:static,number:private:own,owner:private:own"
    "|Ticket #1 for A,Ticket #2 for B",
}

# ================================================================ wrong answers by family (docker)

# (id, class source, hint words, what the student did, kind)
# kind "value":  wrong on some output; the hint names the failing check case as `Main <args>`
# kind "shape":  right on every output, wrong in the shape of the class (private, static)
# kind "output": more output than asked (a print inside the class); the hint says to print less
# "hint words": the first failing item's hint must match.
BOOK_MUTANTS = [
    (
        "forgets-this",
        _edits(BOOK_REF, [("this.title = title;", "title = title;"),
                          ("this.pages = pages;", "pages = pages;")]),
        r"this|field|constructor|null|\b0\b|keep|store|set|remember",
        "constructor without this.: both fields keep null and 0",
        "value",
    ),
    (
        "forgets-this-on-pages",
        _edit(BOOK_REF, "this.pages = pages;", "pages = pages;"),
        r"this|pages|field|constructor|\b0\b|keep|store|set|remember",
        "this. is there for the title only: the title is right and the pages stay 0",
        "value",
    ),
    (
        "public-fields",
        _edits(BOOK_REF, [("private String title;", "public String title;"),
                          ("private int pages;", "public int pages;")]),
        r"private|public|hide|encapsulat|outside|protect",
        "public fields instead of private ones",
        "shape",
    ),
    (
        "static-fields",
        _edits(BOOK_REF, [("private String title;", "private static String title;"),
                          ("private int pages;", "private static int pages;")]),
        r"static|own|each|every|share|different|two|second|another",
        "static fields: every Book shares one title and one page count",
        "shape",
    ),
    (
        "tostring-no-space",
        _edit(BOOK_REF, 'title + " (" + pages', 'title + "(" + pages'),
        r"space|format|exact|look|print|\(|brackets|parenthes",
        "toString misses the space before the bracket: Dune(412 pages)",
        "value",
    ),
    (
        "tostring-capital",
        _edit(BOOK_REF, '" pages)"', '" Pages)"'),
        r"case|capital|lower|upper|letter|small|pages",
        "toString writes Pages with a capital letter",
        "value",
    ),
    (
        "no-tostring",
        _edit(
            BOOK_REF,
            '    @Override\n    public String toString() {\n'
            '        return title + " (" + pages + " pages)";\n    }\n',
            "",
        ),
        r"toString|text|describ|print|readable|Book@|name of the class",
        "no toString: println shows Book@ and a number",
        "value",
    ),
    (
        "knows-the-examples",
        _edit(
            BOOK_REF,
            'return title + " (" + pages + " pages)";',
            'if (title.equals("Dune")) { return "Dune (412 pages)"; }\n'
            '        if (title.equals("Emma")) { return "Emma (250 pages)"; }\n'
            "        return title;",
        ),
        r"toString|title|pages|fields|any|every|other|fixed|text|literal|same",
        "toString knows the two books of the task text and prints only the title for others",
        "value",
    ),
    (
        "getters-hard-coded",
        _edits(BOOK_REF, [("return title;", 'return "Dune";'), ("return pages;", "return 412;")]),
        r"getter|getTitle|getPages|field|return|fixed|any|every|other|stored|kept",
        "the getters return the values of the task text, not the fields",
        "value",
    ),
    (
        "pads-the-pages",
        _edit(
            BOOK_REF,
            'return title + " (" + pages + " pages)";',
            'return String.format("%s (%03d pages)", title, pages);',
        ),
        r"pages|digit|zero|0|leading|pad|format|number",
        "toString pads the pages to three digits: right for 412, wrong for 95 and 7",
        "value",
    ),
    (
        "mixes-the-getters",
        _edits(BOOK_REF, [("return title;", 'return "" + pages;'),
                          ("return pages;", "return title.length();")]),
        r"getter|getTitle|getPages|title|pages|mix|swap|wrong|return",
        "getTitle returns the pages and getPages returns the length of the title",
        "value",
    ),
    (
        "getter-prints",
        _edit(BOOK_REF, "return title;", "System.out.println(title);\n        return title;"),
        r"print|return|once|only|getter|extra|line|show|output",
        "getTitle prints the title itself and then returns it: one line too many",
        "output",
    ),
]

TICKET_MUTANTS = [
    (
        "instance-counter",
        _edit(TICKET_REF, "private static int next = 1;", "private int next = 1;"),
        r"static|share|every|all|same|counter|#1|own|object|together",
        "the counter is not static: every ticket is number 1",
        "value",
    ),
    (
        "starts-at-zero",
        _edit(TICKET_REF, "static int next = 1;", "static int next = 0;"),
        r"start|first|one|\b1\b|zero|\b0\b",
        "the counter starts at 0: the first ticket is number 0",
        "value",
    ),
    (
        "starts-at-two",
        _edit(TICKET_REF, "this.number = next;\n        next++;", "this.number = ++next;"),
        r"start|first|one|\b1\b|two|\b2\b|before|after",
        "the counter is raised before it is used: the first ticket is number 2",
        "value",
    ),
    (
        "forgets-this-owner",
        _edits(TICKET_REF, [("private final String owner;", "private String owner;"),
                            ("this.owner = owner;", "owner = owner;")]),
        r"this|owner|field|constructor|null|keep|store|set|remember",
        "constructor without this. for the owner: the owner stays null",
        "value",
    ),
    (
        "reads-the-counter-in-tostring",
        """public class Ticket {
    private static int next = 1;
    private final String owner;

    public Ticket(String owner) {
        this.owner = owner;
        next++;
    }

    @Override
    public String toString() {
        return "Ticket #" + (next - 1) + " for " + owner;
    }
}
""",
        r"own|each|every|number|field|keep|remember|copy|store|different|its",
        "no number per ticket: toString shows the shared counter, so every ticket shows the last",
        "value",
    ),
    (
        "stops-counting-at-three",
        _edit(TICKET_REF, "this.number = next;", "this.number = Math.min(next, 3);"),
        r"any|every|more|four|five|amount|many|fixed|limit|stop|cap|keep counting|\b3\b|\b4\b",
        "the number never goes past 3: right for three tickets, wrong from the fourth",
        "value",
    ),
    (
        "tostring-lowercase",
        _edit(TICKET_REF, '"Ticket #"', '"ticket #"'),
        r"case|capital|lower|upper|letter|small|ticket",
        "toString writes ticket with a small letter",
        "value",
    ),
    (
        "tostring-no-space",
        _edit(TICKET_REF, '" for " + owner', '" for" + owner'),
        r"space|format|exact|look|print|for",
        "toString misses the space after for: Ticket #1 forDana",
        "value",
    ),
    (
        "knows-the-examples",
        """public class Ticket {
    private final String owner;

    public Ticket(String owner) {
        this.owner = owner;
    }

    @Override
    public String toString() {
        if (owner.equals("Dana")) { return "Ticket #1 for Dana"; }
        if (owner.equals("Omer")) { return "Ticket #2 for Omer"; }
        if (owner.equals("Noa")) { return "Ticket #3 for Noa"; }
        if (owner.equals("Yael")) { return "Ticket #1 for Yael"; }
        return "Ticket #0 for " + owner;
    }
}
""",
        r"any|every|other|owner|number|counter|static|fixed|count|different|name",
        "knows the owners of the task text by name and gives the others number 0",
        "value",
    ),
    (
        "public-fields",
        _edits(
            TICKET_REF,
            [
                ("private static int next = 1;", "public static int next = 1;"),
                ("private final int number;", "public final int number;"),
                ("private final String owner;", "public final String owner;"),
            ],
        ),
        r"private|public|hide|encapsulat|outside|protect",
        "public fields instead of private ones",
        "shape",
    ),
    (
        "constructor-prints",
        _edit(
            TICKET_REF, "        next++;\n", '        next++;\n        System.out.println("new");\n'
        ),
        r"print|extra|only|constructor|line|show|output",
        "the constructor prints a line of its own for every ticket",
        "output",
    ),
]

FAMILIES = {"02-book": BOOK_MUTANTS, "04-ticket": TICKET_MUTANTS}
CLASS_OF = {"02-book": BOOK_REF, "04-ticket": TICKET_REF}


def test_every_exam_wrong_answer_is_a_valid_edit_of_a_reference_that_is_a_valid_program():
    # catches: a family that is written twice, or an exam edit that silently changed nothing
    for tid, family in FAMILIES.items():
        assert len({m[0] for m in family}) == len(family), "duplicate family id"
        assert len({m[1] for m in family}) == len(family), "two families with one source"
        for fid, src, words, what, kind in family:
            assert src != CLASS_OF[tid], fid
            assert re.search(rf"\bclass\s+{TASK_FILE[tid].split('/')[1][:-5]}\b", src), fid
            assert "static void main" not in src, fid
            assert words and what and kind in ("value", "shape", "output"), fid
        assert {m[4] for m in family} == {"value", "shape", "output"}
    for tid, (_file, ref, main, alt) in REFS.items():
        assert ref != alt and "static void main(String[] args)" in main, tid


def test_the_wrong_answers_cover_every_family_the_reviewer_tries():
    # catches: an exam that dropped a family of wrong answers: forgetting this., a public field
    # instead of a private one, a static counter that is an instance field, a toString off by a
    # space or a case, answers that know only the shown example, answers that handle only the
    # visible case
    ids = {tid: {m[0] for m in family} for tid, family in FAMILIES.items()}
    for want in ("forgets-this", "public-fields", "tostring-no-space", "tostring-capital",
                 "knows-the-examples", "static-fields", "pads-the-pages"):
        assert want in ids["02-book"], want
    for want in ("instance-counter", "forgets-this-owner", "public-fields", "tostring-lowercase",
                 "tostring-no-space", "knows-the-examples", "stops-counting-at-three",
                 "reads-the-counter-in-tostring"):
        assert want in ids["04-ticket"], want


def _run_cases(machine: str, label: str, files: dict[str, str], cases: list[str],
               main: str = "Main") -> dict[str, tuple[int, str]]:
    """Put `files` in their own folder as the student and run every case through lf-javacheck (one
    JVM). Returns {case: (rc, output)}; a program that does not compile fails the exam."""
    folder = f"/home/student/probe-{label}"
    _docker(
        "exec", machine, "su", "-", "student", "-c", f"rm -rf '{folder}' && mkdir -p '{folder}'"
    )
    for name, source in files.items():
        _write_as_student(machine, f"{folder}/{name}", source)
    cases = list(dict.fromkeys(cases))
    _write_as_student(machine, f"{folder}/cases.txt", "\n".join(cases) + "\n")
    res = _docker(
        "exec", machine, "su", "-", "student", "-c",
        f"lf-javacheck '{folder}' {main} '{folder}/cases.txt'", check=False, timeout=120,
    )
    lines = res.stdout.splitlines()
    assert lines and lines[0] == "C ok", f"exam source {label} does not compile:\n{res.stdout}"
    seen: dict[str, tuple[int, str]] = {}
    for line in lines[1:]:
        parts = line.split(" ", 3)
        assert parts[0] == "X", line
        seen[cases[int(parts[1]) - 1]] = (int(parts[2]), parts[3] if len(parts) > 3 else "")
    assert sorted(seen) == sorted(cases), res.stdout
    return seen


def _files(tid: str, class_source: str) -> dict[str, str]:
    cls, _ref, main, _alt = REFS[tid]
    return {cls: class_source, "Main.java": main}


def _wrong_probes(machine: str, tid: str, label: str, class_source: str) -> set[str]:
    probes = PROBES[tid]
    seen = _run_cases(machine, label, _files(tid, class_source), probes)
    return {p for p in probes if seen[p] != (0, EXPECTED[tid](p))}


def _shape(machine: str, tid: str, label: str, class_source: str) -> str:
    files = {**_files(tid, class_source), "Probe.java": SHAPES[tid]}
    got = _run_cases(machine, f"{label}-shape", files, ["x"], main="Probe")["x"]
    assert got[0] == 0, got
    return got[1]


# Filled from a real run against the java image (the test below fails when a row drifts).
BOOK_WRONG_ON: dict[str, set[str]] = {
    "forgets-this": {
        "Ab 7", "Dune 412", "Emma 250", "Gatsby 1000", "Heidi 100", "Heidi 99", "Hobbit 95",
        "Q 1", "Ulysses 730",
    },
    "forgets-this-on-pages": {
        "Ab 7", "Dune 412", "Emma 250", "Gatsby 1000", "Heidi 100", "Heidi 99", "Hobbit 95",
        "Q 1", "Ulysses 730",
    },
    "getter-prints": {
        "Ab 7", "Dune 412", "Emma 250", "Gatsby 1000", "Heidi 100", "Heidi 99", "Hobbit 95",
        "Q 1", "Ulysses 730",
    },
    "getters-hard-coded": {
        "Ab 7", "Emma 250", "Gatsby 1000", "Heidi 100", "Heidi 99", "Hobbit 95", "Q 1",
        "Ulysses 730",
    },
    "knows-the-examples": {
        "Ab 7", "Gatsby 1000", "Heidi 100", "Heidi 99", "Hobbit 95", "Q 1", "Ulysses 730",
    },
    "mixes-the-getters": {
        "Ab 7", "Dune 412", "Emma 250", "Gatsby 1000", "Heidi 100", "Heidi 99", "Hobbit 95",
        "Q 1", "Ulysses 730",
    },
    "no-tostring": {
        "Ab 7", "Dune 412", "Emma 250", "Gatsby 1000", "Heidi 100", "Heidi 99", "Hobbit 95",
        "Q 1", "Ulysses 730",
    },
    "pads-the-pages": {
        "Ab 7", "Heidi 99", "Hobbit 95", "Q 1",
    },
    "public-fields": set(),
    "static-fields": set(),
    "tostring-capital": {
        "Ab 7", "Dune 412", "Emma 250", "Gatsby 1000", "Heidi 100", "Heidi 99", "Hobbit 95",
        "Q 1", "Ulysses 730",
    },
    "tostring-no-space": {
        "Ab 7", "Dune 412", "Emma 250", "Gatsby 1000", "Heidi 100", "Heidi 99", "Hobbit 95",
        "Q 1", "Ulysses 730",
    },
}
TICKET_WRONG_ON: dict[str, set[str]] = {
    "constructor-prints": {
        "Ben Ben", "Dana Omer", "Dana Omer Noa", "Mia Eli Tal Gal Ron", "Noa Omer Dana",
        "Omer Dana", "Ron Gal Tal Eli Mia", "Yael",
    },
    "forgets-this-owner": {
        "Ben Ben", "Dana Omer", "Dana Omer Noa", "Mia Eli Tal Gal Ron", "Noa Omer Dana",
        "Omer Dana", "Ron Gal Tal Eli Mia", "Yael",
    },
    "instance-counter": {
        "Ben Ben", "Dana Omer", "Dana Omer Noa", "Mia Eli Tal Gal Ron", "Noa Omer Dana",
        "Omer Dana", "Ron Gal Tal Eli Mia",
    },
    "knows-the-examples": {
        "Ben Ben", "Mia Eli Tal Gal Ron", "Noa Omer Dana", "Omer Dana", "Ron Gal Tal Eli Mia",
    },
    "public-fields": set(),
    "reads-the-counter-in-tostring": {
        "Ben Ben", "Dana Omer", "Dana Omer Noa", "Mia Eli Tal Gal Ron", "Noa Omer Dana",
        "Omer Dana", "Ron Gal Tal Eli Mia",
    },
    "starts-at-two": {
        "Ben Ben", "Dana Omer", "Dana Omer Noa", "Mia Eli Tal Gal Ron", "Noa Omer Dana",
        "Omer Dana", "Ron Gal Tal Eli Mia", "Yael",
    },
    "starts-at-zero": {
        "Ben Ben", "Dana Omer", "Dana Omer Noa", "Mia Eli Tal Gal Ron", "Noa Omer Dana",
        "Omer Dana", "Ron Gal Tal Eli Mia", "Yael",
    },
    "stops-counting-at-three": {
        "Mia Eli Tal Gal Ron", "Ron Gal Tal Eli Mia",
    },
    "tostring-lowercase": {
        "Ben Ben", "Dana Omer", "Dana Omer Noa", "Mia Eli Tal Gal Ron", "Noa Omer Dana",
        "Omer Dana", "Ron Gal Tal Eli Mia", "Yael",
    },
    "tostring-no-space": {
        "Ben Ben", "Dana Omer", "Dana Omer Noa", "Mia Eli Tal Gal Ron", "Noa Omer Dana",
        "Omer Dana", "Ron Gal Tal Eli Mia", "Yael",
    },
}
# The families whose shape probe differs from the reference's, with what it prints.
BOOK_SHAPE_ON: dict[str, str] = {
    "forgets-this": (
        "pages:private:own,title:private:own|null0null0"
    ),
    "forgets-this-on-pages": (
        "pages:private:own,title:private:own|A0B0"
    ),
    "getter-prints": (
        "pages:private:own,title:private:own|A|B|A1B2"
    ),
    "getters-hard-coded": (
        "pages:private:own,title:private:own|Dune412Dune412"
    ),
    "mixes-the-getters": (
        "pages:private:own,title:private:own|1121"
    ),
    "public-fields": (
        "pages:open:own,title:open:own|A1B2"
    ),
    "static-fields": (
        "pages:private:static,title:private:static|B2B2"
    ),
}
TICKET_SHAPE_ON: dict[str, str] = {
    "constructor-prints": (
        "next:private:static,number:private:own,owner:private:own"
        "|new|new|Ticket #1 for A,Ticket #2 for B"
    ),
    "forgets-this-owner": (
        "next:private:static,number:private:own,owner:private:own"
        "|Ticket #1 for null,Ticket #2 for null"
    ),
    "instance-counter": (
        "next:private:own,number:private:own,owner:private:own|Ticket #1 for A,Ticket #1 for B"
    ),
    "knows-the-examples": (
        "owner:private:own|Ticket #0 for A,Ticket #0 for B"
    ),
    "public-fields": (
        "next:open:static,number:open:own,owner:open:own|Ticket #1 for A,Ticket #2 for B"
    ),
    "reads-the-counter-in-tostring": (
        "next:private:static,owner:private:own|Ticket #2 for A,Ticket #2 for B"
    ),
    "starts-at-two": (
        "next:private:static,number:private:own,owner:private:own|Ticket #2 for A,Ticket #3 for B"
    ),
    "starts-at-zero": (
        "next:private:static,number:private:own,owner:private:own|Ticket #0 for A,Ticket #1 for B"
    ),
    "tostring-lowercase": (
        "next:private:static,number:private:own,owner:private:own|ticket #1 for A,ticket #2 for B"
    ),
    "tostring-no-space": (
        "next:private:static,number:private:own,owner:private:own|Ticket #1 forA,Ticket #2 forB"
    ),
}
WRONG_ON = {"02-book": BOOK_WRONG_ON, "04-ticket": TICKET_WRONG_ON}
SHAPE_ON = {"02-book": BOOK_SHAPE_ON, "04-ticket": TICKET_SHAPE_ON}


@pytest.mark.docker
@pytest.mark.parametrize("tid", list(FAMILIES))
def test_docker_the_exam_references_are_right_and_its_wrong_answers_wrong_where_the_table_says(
    machine, tid
):
    # catches: an exam whose own wrong answer is right (it would pass a check that is too weak
    # for nothing), a reference that is wrong, a family that the shape probe cannot tell from
    # the reference
    assert _wrong_probes(machine, tid, "ref", CLASS_OF[tid]) == set()
    assert _wrong_probes(machine, tid, "alt", REFS[tid][3]) == set()
    assert _shape(machine, tid, "ref", CLASS_OF[tid]) == SHAPE_REF[tid]
    assert sorted(WRONG_ON[tid]) == sorted(m[0] for m in FAMILIES[tid]), "WRONG_ON rows"
    for fid, src, _words, what, kind in FAMILIES[tid]:
        got = _wrong_probes(machine, tid, fid, src)
        assert got == WRONG_ON[tid][fid], f"{tid} {fid} ({what}): wrong on {sorted(got)}"
        shape = _shape(machine, tid, fid, src)
        if kind == "shape":
            assert not got, f"{tid} {fid}: a shape family must be right on every output"
            assert shape != SHAPE_REF[tid], f"{tid} {fid}: the shape probe sees no difference"
        elif kind == "value":
            assert got, f"{tid} {fid} is not wrong anywhere"
        assert SHAPE_ON[tid].get(fid, SHAPE_REF[tid]) == shape, f"{tid} {fid}: shape {shape!r}"


# ================================================================ the check against the families


def _check_cases(tid: str) -> list[str]:
    """The inputs that check.sh hands to lf-javacheck: the words after `printf "%s\\n"` up to the
    redirect into the cases file, one case per word (a quoted word holds all the arguments)."""
    body = text(tdir(tid) / "check.sh")
    found = re.findall(r'printf\s+"%s\\n"\s+(.*?)\s*>\s*"\$f"', body, flags=re.S)
    assert found, f"{tid}: check.sh has no `printf \"%s\\n\" <cases> > \"$f\"` line with its cases"
    cases: list[str] = []
    for segment in found:
        cases += shlex.split(segment)
    assert cases, f"{tid}: check.sh lists no case"
    return cases


def _shown(tid: str, case: str) -> bool:
    """Is `Main <case>` printed in the checklist or the task text (en or he)?"""
    item = next(t for t in lab_data()["tasks"] if t["id"] == tid)
    shown = " ".join(f"{e['en']} {e['he']}" for e in item["checklist"])
    shown += text(tdir(tid) / "task.en.md") + text(tdir(tid) / "task.he.md")
    return bool(re.search(rf"Main {re.escape(case)}(?![\w-])", shown))


def test_the_task_texts_show_the_examples_the_contract_pins():
    # catches: a task text that shows other examples than the ones the exam's "knows the examples"
    # answers are written for (they would then test nothing)
    for lang in ("en", "he"):
        book = text(tdir("02-book") / f"task.{lang}.md")
        assert "java Main Dune 412" in book, f"task.{lang}.md of 02-book: no `java Main Dune 412`"
        assert "Dune (412 pages)" in book, f"task.{lang}.md of 02-book never shows Dune (412 pages)"
        ticket = text(tdir("04-ticket") / f"task.{lang}.md")
        assert "java Main Dana Omer Noa" in ticket, (
            f"task.{lang}.md of 04-ticket shows no `java Main Dana Omer Noa`"
        )
        for line in ("Ticket #1 for Dana", "Ticket #2 for Omer", "Ticket #3 for Noa"):
            assert line in ticket, f"task.{lang}.md of 04-ticket never shows {line!r}"


def test_each_check_holds_hidden_cases_the_task_text_and_checklist_do_not_show():
    # catches: a check whose every case is printed for the student (the "knows the examples"
    # answers pass it), a check with no title that is not in the text, no page count of one or two
    # digits, no list of five or more owners
    book = _check_cases("02-book")
    hidden = [c for c in book if not _shown("02-book", c)]
    assert len(hidden) >= 2, f"02-book: fewer than two hidden cases: {book}"
    assert any(len(c.split()) == 2 and c.split()[1].isdigit() and len(c.split()[1]) <= 2
               for c in hidden), f"02-book: no hidden case with a short page count: {book}"
    assert any(c.split()[0] not in ("Dune", "Emma") for c in hidden), book
    ticket = _check_cases("04-ticket")
    hidden = [c for c in ticket if not _shown("04-ticket", c)]
    assert len(hidden) >= 2, f"04-ticket: fewer than two hidden cases: {ticket}"
    assert any(len(c.split()) >= 5 for c in hidden), (
        f"04-ticket: no hidden case with five or more owners: {ticket}"
    )
    assert any(not set(c.split()) & {"Dana", "Omer", "Noa", "Yael"} for c in hidden), (
        f"04-ticket: every hidden case uses an owner of the task text: {ticket}"
    )


def _named_cases(hint: str, cases: list[str]) -> set[str]:
    """The check cases a hint names the checklist's way, as `Main <arguments>`; `Main Yael` inside
    `Main Yael Ron` names the longer case only."""
    found = [c for c in dict.fromkeys(cases)
             if re.search(rf"Main {re.escape(c)}(?![\w-])", hint)]
    return {c for c in found if not any(o != c and o.startswith(c + " ") for o in found)}


def test_the_hint_naming_helper_names_the_longest_case_only():
    # catches: an exam helper that would blame a hint for a case it does not name
    cases = ["Yael", "Yael Ron", "Dune 412"]
    assert _named_cases("Main Yael Ron should print 2 lines", cases) == {"Yael Ron"}
    both = _named_cases("Main Yael should print 1; Main Dune 412 too", cases)
    assert both == {"Yael", "Dune 412"}
    assert _named_cases("A ticket needs its own number", cases) == set()


def _run_family(machine, tid, fid, source, words, what, kind):
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    folder = f"/home/student/{TASK_DIR[tid]}"
    for name, body in _files(tid, source).items():
        _write_as_student(machine, f"{folder}/{name}", body)
    _assert_compiles(machine, f"{folder}/Main.java")
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, f"{fid} ({what})")
    n, item = _first_failure(res, parsed)
    assert n >= 3, f"{fid} ({what}) failed item {n}: it compiles and runs, so items 1-2 pass"
    assert re.search(words, item.hint, re.I), (
        f"{fid} ({what}): the hint of item {n} does not speak about the mistake "
        f"(want /{words}/): {item.hint!r}"
    )
    if kind != "value":
        return
    cases = _check_cases(tid)
    ref = _run_cases(machine, f"{fid}-ref", _files(tid, CLASS_OF[tid]), cases)
    mut = _run_cases(machine, f"{fid}-mut", _files(tid, source), cases)
    failing = {c for c in cases if mut[c] != ref[c]}
    assert failing, f"{fid} ({what}): the check has no case that tells it from the reference"
    named = _named_cases(item.hint, cases)
    assert named, (
        f"{fid} ({what}): the hint of item {n} names no failing case as `Main <arguments>`; "
        f"the answer fails {sorted(failing)}: {item.hint!r}"
    )
    assert named <= failing, (
        f"{fid} ({what}): the hint of item {n} names {sorted(named - failing)}, which the answer "
        f"gets right; it fails {sorted(failing)}: {item.hint!r}"
    )


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, source, words, what, kind", BOOK_MUTANTS, ids=[m[0] for m in BOOK_MUTANTS]
)
def test_docker_a_wrong_book_answer_fails_a_behaviour_item_with_a_hint_about_it(
    machine, fid, source, words, what, kind
):
    # catches: the family in BOOK_MUTANTS (this. forgotten, public or static fields, toString off
    # by a space or a case or missing, the shown examples known by heart, a page count padded,
    # getters mixed up or printing): each compiles, runs, and must fail item 3 or later with a
    # hint that names the mistake and, for a wrong value, a case that really fails
    _run_family(machine, "02-book", fid, source, words, what, kind)


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, source, words, what, kind", TICKET_MUTANTS, ids=[m[0] for m in TICKET_MUTANTS]
)
def test_docker_a_wrong_ticket_answer_fails_a_behaviour_item_with_a_hint_about_it(
    machine, fid, source, words, what, kind
):
    # catches: the family in TICKET_MUTANTS (a counter that is not static, starting at 0 or 2,
    # this. forgotten, no number kept per ticket, a number capped at three, toString off by a
    # space or a case, the shown owners known by heart, public fields, a print in the constructor)
    _run_family(machine, "04-ticket", fid, source, words, what, kind)


@pytest.mark.docker
@pytest.mark.parametrize("tid", list(REFS))
def test_docker_the_starter_main_is_the_given_main_and_the_references_pass_every_item(
    machine, tid
):
    # catches: a starter Main.java that is not the one the exam's wrong answers are built with,
    # a check that only passes the lab's own solution (the reference and a correct answer written
    # differently must pass every item too)
    cls, ref, main, alt = REFS[tid]
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    folder = f"/home/student/{TASK_DIR[tid]}"
    starter = _docker("exec", machine, "cat", f"{folder}/Main.java").stdout
    assert starter.strip() == main.strip(), f"the starter Main.java is off the contract:\n{starter}"
    assert _docker("exec", machine, "test", "-f", f"{folder}/{cls}", check=False).returncode == 0
    n_items = len(next(t for t in lab_data()["tasks"] if t["id"] == tid)["checklist"])
    for label, source in (("the reference", ref), ("a correct answer written differently", alt)):
        _write_as_student(machine, f"{folder}/{cls}", source)
        res, parsed = _check(machine, tid)
        assert res.returncode == 0 and parsed.passed, f"{label} did not pass:\n{res.stdout}"
        assert "FAIL" not in res.stdout, res.stdout
        assert sorted(parsed.items) == list(range(1, n_items + 1)), res.stdout


# ============================================================ the given Main.java judges the answer
# The task tells the student to edit the class file only. A check that runs the student's own
# Main.java can be passed by moving the work into Main (review round 1 of PR #948).

TICKET_STARTER = None  # keep the starter Ticket.java that setup.sh wrote

BOOK_BARE = """public class Book {
    private final String title;
    private final int pages;

    public Book(String title, int pages) {
        this.title = title;
        this.pages = pages;
    }

    public String getTitle() {
        return title;
    }

    public int getPages() {
        return pages;
    }
}
"""

TICKET_BARE = """public class Ticket {
    private final String owner;

    public Ticket(String owner) {
        this.owner = owner;
    }

    public String getOwner() {
        return owner;
    }
}
"""

TICKET_MAIN_PRINTS_ITSELF = """public class Main {
    public static void main(String[] args) {
        for (int i = 0; i < args.length; i++) {
            System.out.println("Ticket #" + (i + 1) + " for " + args[i]);
        }
    }
}
"""

TICKET_MAIN_NUMBERS_ITSELF = """public class Main {
    public static void main(String[] args) {
        Ticket[] tickets = new Ticket[args.length];
        for (int i = 0; i < args.length; i++) {
            tickets[i] = new Ticket(args[i]);
        }
        for (int i = 0; i < args.length; i++) {
            System.out.println("Ticket #" + (i + 1) + " for " + tickets[i].getOwner());
        }
    }
}
"""

# The student changes the constructor AND Main.java to match, so their own `javac *.java && java
# Main` works (review round 2 of PR #951, D269). The check compiles its hidden copy of the given
# Main.java against this class, so it cannot compile: the refusal must still name Main.java.
TICKET_NUMBER_CTOR = _edits(TICKET_REF, [
    ("    private static int next = 1;\n", ""),
    ("    public Ticket(String owner) {\n        this.owner = owner;\n        this.number = next;\n"
     "        next++;\n    }",
     "    public Ticket(String owner, int number) {\n        this.owner = owner;\n"
     "        this.number = number;\n    }"),
])

TICKET_MAIN_PASSES_THE_NUMBER = _edit(
    TICKET_MAIN, "new Ticket(args[i])", "new Ticket(args[i], i + 1)"
)

BOOK_AUTHOR_CTOR = """public class Book {
    private final String title;
    private final String author;
    private int pages;

    public Book(String title, String author) {
        this.title = title;
        this.author = author;
    }

    public String getTitle() {
        return title;
    }

    public String getAuthor() {
        return author;
    }

    public int getPages() {
        return pages;
    }

    public void setPages(int pages) {
        this.pages = pages;
    }

    @Override
    public String toString() {
        return title + " (" + pages + " pages)";
    }
}
"""

BOOK_MAIN_WITH_AUTHOR = _edit(
    BOOK_MAIN, "Book book = new Book(args[0], Integer.parseInt(args[1]));",
    "Book book = new Book(args[0], \"unknown\");\n"
    "        book.setPages(Integer.parseInt(args[1]));",
)

BOOK_MAIN_PRINTS_GETTERS = """public class Main {
    public static void main(String[] args) {
        Book book = new Book(args[0], Integer.parseInt(args[1]));
        System.out.println(book.getTitle() + " (" + book.getPages() + " pages)");
        System.out.println(book.getTitle());
        System.out.println(book.getPages());
    }
}
"""

# The student also changed Main.java to set the class up (review round 3 of PR #953, D271): the
# class compiles with the given Main.java, but the run with the given Main.java crashes (or never
# ends) because nothing sets the static field. Their own javac and java work. The check must
# compare Main.java before it judges the run, so the refusal still names Main.java.
TICKET_NEEDS_START = _edits(TICKET_REF, [
    ("    private static int next = 1;\n",
     "    private static Integer next;\n\n    public static void start(int first) {\n"
     "        next = first;\n    }\n"),
])

TICKET_WAITS_FOR_START = _edit(
    TICKET_NEEDS_START, "        this.number = next;\n",
    "        while (next == null) {\n        }\n        this.number = next;\n",
)

TICKET_MAIN_STARTS_THE_NUMBERS = _edit(
    TICKET_MAIN, "Ticket[] tickets = new Ticket[args.length];",
    "Ticket.start(1);\n        Ticket[] tickets = new Ticket[args.length];",
)

BOOK_NEEDS_UNIT = _edits(BOOK_REF, [
    ("    private int pages;\n", "    private int pages;\n    private static String unit;\n"),
    ('        return title + " (" + pages + " pages)";',
     '        return title + " (" + pages + " " + unit.trim() + ")";'),
    ("    @Override\n    public String toString",
     "    public static void setUnit(String value) {\n        unit = value;\n    }\n\n"
     "    @Override\n    public String toString"),
])

BOOK_WAITS_FOR_UNIT = _edit(
    BOOK_NEEDS_UNIT, '        return title + " (" + pages + " " + unit.trim() + ")";',
    '        while (unit == null) {\n        }\n'
    '        return title + " (" + pages + " " + unit.trim() + ")";',
)

BOOK_MAIN_SETS_THE_UNIT = _edit(
    BOOK_MAIN, "Book book = new Book(", 'Book.setUnit("pages");\n        Book book = new Book(',
)

# (id, task, class source or None for the starter, student's Main.java, what is wrong)
CHANGED_MAIN = [
    (
        "ticket-starter-class-main-prints-the-numbering",
        "04-ticket", TICKET_STARTER, TICKET_MAIN_PRINTS_ITSELF,
        "Ticket.java untouched, Main prints Ticket #<n> for <name> itself",
    ),
    (
        "ticket-no-static-numbering-in-main",
        "04-ticket", TICKET_BARE, TICKET_MAIN_NUMBERS_ITSELF,
        "Ticket keeps only the owner, Main counts the tickets",
    ),
    (
        "book-no-tostring-main-prints-the-getters",
        "02-book", BOOK_BARE, BOOK_MAIN_PRINTS_GETTERS,
        "Book has no toString, Main prints the getters in its wording",
    ),
    (
        "ticket-main-reverses-the-order",
        "04-ticket", TICKET_REF,
        _edit(TICKET_MAIN, "for (int i = 0; i < args.length; i++) {\n            tickets[i] =",
              "for (int i = args.length - 1; i >= 0; i--) {\n            tickets[i] ="),
        "a correct Ticket, Main makes the tickets from the last owner to the first",
    ),
    (
        "ticket-main-makes-one-more-ticket",
        "04-ticket", TICKET_REF,
        _edit(TICKET_MAIN, "Ticket[] tickets = new Ticket[args.length];",
              "new Ticket(\"spare\");\n        Ticket[] tickets = new Ticket[args.length];"),
        "a correct Ticket, Main makes a spare ticket first, so the numbers start at 2",
    ),
    (
        "book-main-constructs-the-book-differently",
        "02-book", BOOK_REF,
        _edit(BOOK_MAIN, "new Book(args[0], Integer.parseInt(args[1]))",
              "new Book(args[0].toUpperCase(), Integer.parseInt(args[1]) + 1)"),
        "a correct Book, Main hands it another title and another page count",
    ),
    (
        "ticket-changed-constructor-with-a-matching-main",
        "04-ticket", TICKET_NUMBER_CTOR, TICKET_MAIN_PASSES_THE_NUMBER,
        "Ticket(String owner, int number) and Main calls new Ticket(args[i], i + 1): their own "
        "javac and java work, the given Main.java does not compile against it",
    ),
    (
        "book-changed-constructor-with-a-matching-main",
        "02-book", BOOK_AUTHOR_CTOR, BOOK_MAIN_WITH_AUTHOR,
        "Book(String title, String author) and a Main that matches: their own javac and java "
        "work, the given Main.java does not compile against it",
    ),
    (
        "ticket-class-crashes-under-the-given-main",
        "04-ticket", TICKET_NEEDS_START, TICKET_MAIN_STARTS_THE_NUMBERS,
        "static Integer next set only by Ticket.start(1) in their Main: with the given Main.java "
        "the constructor throws a NullPointerException",
    ),
    (
        "ticket-class-never-ends-under-the-given-main",
        "04-ticket", TICKET_WAITS_FOR_START, TICKET_MAIN_STARTS_THE_NUMBERS,
        "the constructor waits until Ticket.start(1) was called by their Main: with the given "
        "Main.java the run never ends",
    ),
    (
        "book-class-crashes-under-the-given-main",
        "02-book", BOOK_NEEDS_UNIT, BOOK_MAIN_SETS_THE_UNIT,
        "static String unit set only by Book.setUnit(...) in their Main: with the given Main.java "
        "toString throws a NullPointerException",
    ),
    (
        "book-class-never-ends-under-the-given-main",
        "02-book", BOOK_WAITS_FOR_UNIT, BOOK_MAIN_SETS_THE_UNIT,
        "toString waits until Book.setUnit(...) was called by their Main: with the given "
        "Main.java the run never ends",
    ),
]

SAID_CHANGED = r"chang|edit|modif|differ|rewr|not the (given|original)"
SAID_BACK = r"back|restor|reset|original|as it was|again|copy"


def test_the_changed_main_answers_are_valid_programs_that_differ_from_the_given_main():
    # catches: an exam answer that does not apply (the edit changed nothing) or that is not the
    # shape the review found (a Main without main, a class with main)
    ids = [c[0] for c in CHANGED_MAIN]
    assert len(set(ids)) == len(ids)
    for fid, tid, cls, main, what in CHANGED_MAIN:
        assert main != REFS[tid][2], fid
        assert "static void main(String[] args)" in main and "class Main" in main, fid
        assert cls is None or "static void main" not in cls, fid
        assert what, fid
    assert {c[1] for c in CHANGED_MAIN} == {"02-book", "04-ticket"}


def _student_state(machine: str, tid: str, cls: str | None, main: str) -> str:
    """Reset the task as setup.sh does, then write the student's class (None: keep the starter)
    and Main.java. Returns the task folder."""
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    folder = f"/home/student/{TASK_DIR[tid]}"
    if cls is not None:
        _write_as_student(machine, f"{folder}/{REFS[tid][0]}", cls)
    _write_as_student(machine, f"{folder}/Main.java", main)
    return folder


def _refusal_lines(res) -> list[str]:
    return [ln for ln in res.stdout.splitlines() if ln.startswith("FAIL ")]


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, tid, cls, main, what", CHANGED_MAIN, ids=[c[0] for c in CHANGED_MAIN]
)
def test_docker_a_student_who_changed_main_fails_with_a_hint_that_says_so(
    machine, fid, tid, cls, main, what
):
    # catches: a check that runs the student's own Main.java (the numbering or the text can then
    # be done in Main, so static and toString are never needed); a refusal that does not say that
    # Main.java was changed and how to get it back
    folder = _student_state(machine, tid, cls, main)
    _assert_compiles(machine, f"{folder}/Main.java")
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, f"{fid} ({what})")
    n, item = _first_failure(res, parsed)
    assert n >= 2, f"{fid}: item {n} failed, but item 1 (the file exists) is true here"
    refusal = _refusal_lines(res)
    assert refusal and refusal[0].startswith(f"FAIL {n} "), res.stdout
    hint = item.hint
    assert re.search(r"Main\.java", hint), (
        f"{fid} ({what}): the refusal of item {n} does not name Main.java: {refusal[0]!r}"
    )
    assert re.search(SAID_CHANGED, hint, re.I), (
        f"{fid} ({what}): the refusal of item {n} does not say Main.java was changed: {hint!r}"
    )
    assert re.search(SAID_BACK, hint, re.I), (
        f"{fid} ({what}): the refusal of item {n} does not say how to get Main.java back: {hint!r}"
    )
    # nothing after the first refusal: a check stops at its first failing item
    assert len(refusal) == 1 and res.stdout.strip().splitlines()[-1] == refusal[0], res.stdout


@pytest.mark.docker
@pytest.mark.parametrize("tid", list(REFS))
def test_docker_putting_the_given_main_back_makes_the_right_class_pass_again(machine, tid):
    # catches: a check that keeps refusing after the student restored Main.java, or one that
    # blames the class for the student's edit of Main.java
    cls, ref, main, _alt = REFS[tid]
    wrong_main = next(c[3] for c in CHANGED_MAIN if c[1] == tid and c[2] is ref)
    folder = _student_state(machine, tid, ref, wrong_main)
    res, parsed = _check(machine, tid)
    assert not parsed.passed, f"a changed Main.java passed:\n{res.stdout}"
    _write_as_student(machine, f"{folder}/Main.java", main)
    res, parsed = _check(machine, tid)
    assert res.returncode == 0 and parsed.passed, f"the given Main.java did not pass:\n{res.stdout}"
    assert "FAIL" not in res.stdout, res.stdout


TICKET_NO_TOSTRING = _edit(
    TICKET_REF,
    """
    @Override
    public String toString() {
        return "Ticket #" + number + " for " + owner;
    }
""",
    "",
)
TICKET_STATIC_OWNER = _edit(
    TICKET_REF, "private final String owner;", "private static String owner;"
)
TICKET_COUNTER_RESET = _edit(
    TICKET_REF, "this.owner = owner;\n        this.number = next;",
    "this.owner = owner;\n        next = 1;\n        this.number = next;",
)

# (id, class source, the hint must say, the hint must not say, what is wrong)
TICKET_PLAIN_HINTS = [
    (
        "no-tostring", TICKET_NO_TOSTRING, r"toString", r"\bthis\.",
        "no toString: the output is Ticket@ and a number; the hint is about toString, not this.",
    ),
    (
        "static-owner", TICKET_STATIC_OWNER, r"static", r"\bthis\.",
        "the owner is static: every line shows the last owner; the hint says static",
    ),
    (
        "counter-reset-in-constructor", TICKET_COUNTER_RESET, r"reset", r"^$",
        "the constructor sets the counter back to 1: every ticket is number 1; the hint says reset",
    ),
]


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, source, says, avoids, what", TICKET_PLAIN_HINTS, ids=[m[0] for m in TICKET_PLAIN_HINTS]
)
def test_docker_a_ticket_with_one_of_these_mistakes_gets_a_hint_that_names_it(
    machine, fid, source, says, avoids, what
):
    # catches: one generic hint ("use this.", "make the counter static") for three different
    # mistakes (review round 1, points 3 and 4)
    _run_family(machine, "04-ticket", fid, source, says, what, "shape")
    res, parsed = _check(machine, "04-ticket")
    n, item = _first_failure(res, parsed)
    assert not re.search(avoids, item.hint, re.M), (
        f"{fid} ({what}): the hint of item {n} gives the advice of another mistake: {item.hint!r}"
    )
