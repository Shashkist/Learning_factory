"""Acceptance tests for issue #844: the java-5 lab (Inheritance, interfaces, polymorphism).

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 7 lab 5 (`extends`,
`implements`, abstract classes, default and static interface methods, overriding) and section 6 P3
(theory, hints, "Why it works", the six style rules) and P5 (checks with lf-javacheck, under
15 s); plan docs/superpowers/plans/2026-12-07-java-course.md tasks 11-24 (java-5 is task 13).

Contract fixed by this exam (the content author follows it)
-----------------------------------------------------------
1. Folder `labs/content/java/java-5/` with `lab.yaml` (`id: java-5`, `course: java`, `image: java`,
   `module: 2`, `lesson: 5`, en and he title and description, no internet, no sudo), `theory.en.md`
   and `theory.he.md`. Five tasks, in this order and with these ids (folder names under `tasks/`
   for the hands-on ones):

       01-extends-quiz     quiz       what a subclass gets from `extends` (says "extends")
       02-shapes           hands-on   ~/shapes/Rectangle.java (+ GIVEN Shape.java and Main.java)
       03-override-quiz    quiz       which method runs for a Shape variable that holds a
                                      Rectangle (says "override" or "polymorphism")
       04-coffee           hands-on   ~/coffee/Coffee.java (+ GIVEN Priced.java and Main.java)
       05-default-quiz     quiz       default and static interface methods (says "default" or
                                      "interface")

2. The student edits ONE class file. Every other `.java` file of the task folder is GIVEN by
   `setup.sh` and is exactly the exam's text below (`SHAPE_GIVEN`, `RECT_MAIN`, `PRICED_GIVEN`,
   `COFFEE_MAIN`; compared ignoring spaces and blank lines). The check runs the student's folder
   through `lf-javacheck` using ONLY the student's class file plus its own copies of the given
   files (class `Main`), so the given files are judged as given, never as the student left them.
   The starter class compiles, so an untouched task fails an item from 3 on.
   `02-shapes`: `Shape` is an abstract class (`private final String name`, a `protected` constructor
   `Shape(String name)`, `getName()`, `public abstract int area()`, and `describe()` returning
   `<name> with area <area>`). The student writes `Rectangle extends Shape`:
   `Rectangle(int width, int height)` calls `super("Rectangle")`, keeps private fields, overrides
   `area()` (width times height) and overrides `describe()` so that it returns
   `super.describe() + ", <width> by <height>"`. The given `Main` reads pairs of numbers, makes one
   `Rectangle` per pair, prints `describe()` of each and then `Total area <sum>`.
   `java Main 3 4` prints `Rectangle with area 12, 3 by 4` and `Total area 12`.
   `04-coffee`: `Priced` is an interface (`int priceInCents()`, a default `label()` returning
   `Price: <price> cents`, a static `free()` returning a `Priced` that costs 0). The student writes
   `Coffee implements Priced`: `Coffee(int shots)`, private field, `priceInCents()` is 300 plus 50
   for each shot, and `label()` is overridden to return
   `Coffee with <shots> shots, ` followed by the text of the interface's default method
   (`Priced.super.label()`). The given `Main` makes one `Coffee` per argument, prints `label()` of
   each, then `Total <sum> cents`, then the label of `Priced.free()`.
   `java Main 2` prints `Coffee with 2 shots, Price: 400 cents`, `Total 400 cents` and
   `Price: 0 cents`. The task texts show exactly these two examples (the command and every line it
   prints) and the check holds hidden cases it does not show: rectangles whose numbers are not 3
   and 4 and a list of four or more rectangles; coffees whose shots are not 2, a shot count over 3
   and a list of five or more coffees.
3. Checklist of each hands-on task (en and he, 4 items or more): item 1 says the file
   (`shapes/Rectangle.java`, `coffee/Coffee.java`) exists, item 2 says it compiles and finishes, the
   items from 3 on are the behaviour. A wrong-but-compiling answer passes items 1 and 2 and fails
   an item from 3 on. A check script stops at its first failing item, so the items are ordered so
   that each family of wrong answers trips its own.
4. The hint of a failing item about a VALUE (a wrong line of output) names the failing case the way
   the checklist does, as `Main <arguments>` (for example `Main 3 4 should print ...`), and only
   cases that failed: a hint that talks about a case the answer gets right is a wrong hint. Items
   about the SHAPE of the class (private fields) name the idea in plain words (`private`).
5. Every hands-on task folder `tasks/<id>/` has `task`, `hint` and `solution` texts in en and he,
   and `setup.sh`, `check.sh`, `solution.sh` (LF endings, shebang, 100755 in git). Each solution
   text ends with a section titled "Why it works". A hint never contains a line of the answer.
6. `check.sh` runs the student's code through `lf-javacheck` as `student`
   (`su student -s /bin/sh -c ...`), puts its cases in the line
   `printf "%s\\n" "<args>" "<args>" ... > "$f"` (the same shape as java-3's and java-4's checks),
   prints `PASS <n>` / `FAIL <n> <plain hint>` for every item and exits 0 only when all pass. Shape
   items (private) may use a second small program the check writes itself.
7. The wrong-but-compiling answers are written out in this exam, by family (`RECT_MUTANTS`,
   `COFFEE_MUTANTS`): each is the reference with ONE plausible mistake (overloading where the
   lesson says to override, a wrong name handed to `super(...)`, an abstract method implemented by
   a stub that returns a wrong value, the default method called on the wrong object, ...); the
   exam verifies against the real JVM that each is wrong exactly where its table says. Generic
   mutants (an empty `main`, a `main` that prints `0`, loop bounds moved, loops that end early, a
   broken brace) must fail too.
8. The behaviour items are judged with the GIVEN files, never with a given file the student
   changed (the task says "edit only the class file"). A student whose `Main.java`, `Shape.java` or
   `Priced.java` differs from the given text fails: the check prints `FAIL <n> <hint>` (n from 2
   on) whose hint names the changed file, says it was changed (changed, edited, differs) and says
   how to get it back (put it back, restore, as it was, original). The comparison runs before any
   other item-2 branch: whatever the run did (compile error, crash, never ends, or even the right
   output) a changed given file is refused by name. `CHANGED_GIVEN` below writes the rows out.
   Putting the given files back (with the right class) must pass every item again. Plainer hints
   (not blocking): `TEXT_HINTS` below, a hint per mistake, never the advice of another mistake.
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
LAB_DIR = CONTENT_ROOT / "java" / "java-5"
JAVA_DIR = REPO_ROOT / "labs" / "images" / "java"
LAB_ID = "java-5"
EXAM_TAG = "lf-lab-java:exam"
BUILD_CAPS = (540, 300)  # attempt 1; one retry only after a timeout (D250 amendment 1)
HEBREW = re.compile("[֐-׿]")
MISSING = "<lab java-5 is missing>"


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
    assert tid != MISSING, "labs/content/java/java-5/lab.yaml is missing (the lab is not written)"
    return LAB_DIR / "tasks" / tid


def md_files() -> list[Path]:
    assert LAB_DIR.is_dir(), "labs/content/java/java-5/ is missing"
    return sorted(LAB_DIR.rglob("*.md"))


# ================================================================ the lab content


def test_the_lab_folder_has_the_course_image_module_and_lesson_the_issue_names():
    # catches: a lab left in the default course, a term image (no JDK, no lf-javacheck), a lab in
    # the wrong place of the syllabus (module 2, lesson 5)
    data = lab_data()
    assert data["id"] == LAB_ID
    assert data["course"] == "java"
    assert data["image"] == "java"
    assert (data["module"], data["lesson"]) == (2, 5)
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
    errors = {k: v for k, v in result.errors.items() if "java-5" in k.split("/")}
    assert not errors, errors
    assert LAB_ID in result.labs, sorted(result.labs)
    lab = result.labs[LAB_ID]
    assert (lab.course, lab.image, lab.module, lab.lesson) == ("java", "java", 2, 5)
    assert lab.has_theory
    assert lab.path.name == "java-5"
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
    ("01-extends-quiz", "quiz"),
    ("02-shapes", "hands-on"),
    ("03-override-quiz", "quiz"),
    ("04-coffee", "hands-on"),
    ("05-default-quiz", "quiz"),
]
TASK_DIR = {"02-shapes": "shapes", "04-coffee": "coffee"}
TASK_FILE = {"02-shapes": "shapes/Rectangle.java", "04-coffee": "coffee/Coffee.java"}
QUIZ_TOPIC = {
    "01-extends-quiz": r"\bextends\b",
    "03-override-quiz": r"overrid|polymorph",
    "05-default-quiz": r"\bdefault\b|\binterface\b",
}


def test_the_tasks_are_the_five_the_contract_names_in_order():
    # catches: tasks that drift from the contract at the top of this file: the exam's wrong
    # answers (written for 02-shapes and 04-coffee) would then test nothing
    tasks = [(t["id"], t["kind"]) for t in lab_data()["tasks"]]
    assert tasks == PINNED, tasks


def test_each_quiz_asks_about_its_point_of_the_lesson():
    # catches: spec section 7 lab 5 names `extends`, overriding and interfaces with default
    # methods; a quiz that asks about something else leaves a point of the lesson untested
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


def test_the_shapes_solution_extends_calls_super_overrides_and_keeps_fields_private():
    # catches: a lesson on inheritance whose answer skips the idea: `extends`, the constructor
    # that hands the name up with super(...), the abstract method implemented, a method overridden
    # that calls the parent's version with super.
    src = _solution_source("02-shapes")
    assert "shapes/Rectangle.java" in src and re.search(r"\bclass\s+Rectangle\b", src)
    assert re.search(r"\bclass\s+Rectangle\s+extends\s+Shape\b", src), "no `extends Shape`"
    assert re.search(r"\bsuper\s*\(", src), "the constructor never calls super(...)"
    assert re.search(r"\bsuper\.describe\s*\(", src), "describe never calls the parent's version"
    assert src.count("@Override") >= 2, "area() and describe() are both overrides"
    assert re.search(r"\bint\s+area\s*\(\s*\)", src) and re.search(r"String\s+describe", src)
    assert re.search(r"\bprivate\s+(?:final\s+)?int\s+width\b", src), "width is not private"
    assert re.search(r"\bprivate\s+(?:final\s+)?int\s+height\b", src), "height is not private"


def test_the_coffee_solution_implements_the_interface_and_uses_its_default_method():
    # catches: a task about interfaces whose answer never says `implements`, never overrides a
    # default method and never reaches the interface's own version with Priced.super.
    src = _solution_source("04-coffee")
    assert "coffee/Coffee.java" in src and re.search(r"\bclass\s+Coffee\b", src)
    assert re.search(r"\bclass\s+Coffee\s+implements\s+Priced\b", src), "no `implements Priced`"
    assert re.search(r"\bPriced\.super\.label\s*\(\s*\)", src), "no Priced.super.label()"
    assert src.count("@Override") >= 2, "priceInCents() and label() are both overrides"
    assert re.search(r"\bint\s+priceInCents\s*\(\s*\)", src) and re.search(r"String\s+label", src)
    assert re.search(r"\bprivate\s+(?:final\s+)?int\s+shots\b", src), "shots is not private"


def test_the_solutions_do_not_write_the_given_files_over_again():
    # catches: a solution.sh that rewrites the given Main.java, Shape.java or Priced.java (the
    # answer is the one class file, spec section 7 lab 5)
    for tid, given in (("02-shapes", ("Shape.java", "Main.java")),
                       ("04-coffee", ("Priced.java", "Main.java"))):
        src = _solution_source(tid)
        for name in given:
            assert f"{TASK_DIR[tid]}/{name}" not in src, f"{tid}: solution.sh writes {name}"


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
    # catches: a lesson that skips a point of the spec table (extends, implements, abstract
    # classes, default and static interface methods, overriding) or its classic mistakes: an
    # overload that is taken for an override, and a subclass whose constructor never calls
    # super(...) when the parent has no constructor without parameters
    en = text(LAB_DIR / "theory.en.md")
    low = en.lower()
    for word in (
        "extends", "implements", "interface", "abstract", "super", "override", "default",
        "static", "polymorphism", "subclass", "inherit",
    ):
        assert word in low, f"theory.en.md never mentions {word}"
    for code in (
        "extends ", "implements ", "abstract ", "@Override", "super(", "default ", "static ",
    ):
        assert code in en, f"theory.en.md never shows {code!r} in code"
    assert re.search(r"overload", low), "theory.en.md never says what an overload is"
    assert re.search(r"same (name|signature)|exact(ly)? the same|same parameters", low), (
        "theory.en.md never says that an override has the same name and parameters"
    )
    assert re.search(
        r"first (line|statement)|parent.{0,40}constructor|no-argument|no arguments", low
    ), (
        "theory.en.md never explains that super(...) has to start the constructor"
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


@pytest.mark.parametrize("tid", hands_on_ids())
def test_setup_writes_the_given_files_and_a_starter_class(tid):
    # catches: a setup that leaves out a given file (the check would judge a folder without the
    # abstract class or the interface) or one that does not write the starter class
    body = text(tdir(tid) / "setup.sh")
    for name in (*GIVEN_FILES[tid], REFS[tid][0]):
        assert name in body, f"setup.sh of {tid} never writes {name}"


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
    assert ids != [MISSING], "labs/content/java/java-5/lab.yaml is missing (the lab is not written)"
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
    # generic mutants can break (the given Main.java of both tasks loops over args)
    sources = {
        tid: text(tdir(tid) / "setup.sh") + text(tdir(tid) / "solution.sh")
        for tid in hands_on_ids()
    }
    assert sources, "no hands-on task"
    for name, mutate in MUTATORS.items():
        assert any(mutate(src) != src for src in sources.values()), (
            f"no setup.sh or solution.sh can be mutated by {name}: the starter Main.java of "
            "the tasks must have a counted `for` with a < <= > >= bound and a braced body"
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

SHAPE_GIVEN = """public abstract class Shape {
    private final String name;

    protected Shape(String name) {
        this.name = name;
    }

    public String getName() {
        return name;
    }

    public abstract int area();

    public String describe() {
        return name + " with area " + area();
    }
}
"""

RECT_MAIN = """public class Main {
    public static void main(String[] args) {
        Shape[] shapes = new Shape[args.length / 2];
        int total = 0;
        for (int i = 0; i < shapes.length; i++) {
            int w = Integer.parseInt(args[2 * i]);
            int h = Integer.parseInt(args[2 * i + 1]);
            shapes[i] = new Rectangle(w, h);
            total += shapes[i].area();
        }
        for (int i = 0; i < shapes.length; i++) {
            System.out.println(shapes[i].describe());
        }
        System.out.println("Total area " + total);
    }
}
"""

RECT_REF = """public class Rectangle extends Shape {
    private final int width;
    private final int height;

    public Rectangle(int width, int height) {
        super("Rectangle");
        this.width = width;
        this.height = height;
    }

    @Override
    public int area() {
        return width * height;
    }

    @Override
    public String describe() {
        return super.describe() + ", " + width + " by " + height;
    }
}
"""

# Correct answers written differently: they must pass every item (a check that only knows the
# reference's spelling is a wrong check).
RECT_ALT = """public class Rectangle extends Shape {
    private final int width;
    private final int height;

    public Rectangle(int width, int height) {
        super("Rectangle");
        this.width = width;
        this.height = height;
    }

    @Override
    public int area() {
        return this.width * this.height;
    }

    @Override
    public String describe() {
        return getName() + " with area " + area() + ", " + this.width + " by " + this.height;
    }
}
"""

PRICED_GIVEN = """public interface Priced {
    int priceInCents();

    default String label() {
        return "Price: " + priceInCents() + " cents";
    }

    static Priced free() {
        return () -> 0;
    }
}
"""

COFFEE_MAIN = """public class Main {
    public static void main(String[] args) {
        Priced[] items = new Priced[args.length];
        int total = 0;
        for (int i = 0; i < args.length; i++) {
            items[i] = new Coffee(Integer.parseInt(args[i]));
            total += items[i].priceInCents();
        }
        for (int i = 0; i < args.length; i++) {
            System.out.println(items[i].label());
        }
        System.out.println("Total " + total + " cents");
        System.out.println(Priced.free().label());
    }
}
"""

COFFEE_REF = """public class Coffee implements Priced {
    private final int shots;

    public Coffee(int shots) {
        this.shots = shots;
    }

    @Override
    public int priceInCents() {
        return 300 + 50 * shots;
    }

    @Override
    public String label() {
        return "Coffee with " + shots + " shots, " + Priced.super.label();
    }
}
"""

COFFEE_ALT = """public class Coffee implements Priced {
    private final int shots;

    public Coffee(int shots) {
        this.shots = shots;
    }

    @Override
    public int priceInCents() {
        return shots * 50 + 300;
    }

    @Override
    public String label() {
        return "Coffee with " + this.shots + " shots, Price: " + priceInCents() + " cents";
    }
}
"""

GIVEN_FILES = {
    "02-shapes": {"Shape.java": SHAPE_GIVEN, "Main.java": RECT_MAIN},
    "04-coffee": {"Priced.java": PRICED_GIVEN, "Main.java": COFFEE_MAIN},
}

# task -> (class file, reference class, an alternative correct class)
REFS = {
    "02-shapes": ("Rectangle.java", RECT_REF, RECT_ALT),
    "04-coffee": ("Coffee.java", COFFEE_REF, COFFEE_ALT),
}
CLASS_OF = {"02-shapes": RECT_REF, "04-coffee": COFFEE_REF}


def _numbers(case: str) -> list[int]:
    return [int(w) for w in case.split()]


def _rect_expected(case: str) -> str:
    nums = _numbers(case)
    pairs = list(zip(nums[::2], nums[1::2], strict=False))
    lines = [f"Rectangle with area {w * h}, {w} by {h}" for w, h in pairs]
    lines.append(f"Total area {sum(w * h for w, h in pairs)}")
    return "|".join(lines)


def _coffee_expected(case: str) -> str:
    shots = _numbers(case)
    lines = [f"Coffee with {n} shots, Price: {300 + 50 * n} cents" for n in shots]
    lines.append(f"Total {sum(300 + 50 * n for n in shots)} cents")
    lines.append("Price: 0 cents")
    return "|".join(lines)


EXPECTED = {"02-shapes": _rect_expected, "04-coffee": _coffee_expected}

# Probe inputs: one case per line. They are the exam's own evidence that each wrong answer below
# is wrong where its table says; the lab's checks choose their own cases. Each set is closed under
# reversing the list, so a mistake about the first or the last item shows.
RECT_PROBES = [
    "3 4", "5 2", "1 1", "2 2", "10 10", "2 3 4 5", "4 5 2 3", "7 1 1 7 3 3", "3 3 1 7 7 1",
    "1 2 3 4 5 6 7 8 9 10", "9 10 7 8 5 6 3 4 1 2", "6 1 2 8", "2 8 6 1",
]
COFFEE_PROBES = [
    "2", "0", "1", "4", "7", "0 1 4", "4 1 0", "3 3 3 3 3", "5 0 2 7 1", "1 7 2 0 5",
    "2 2", "6 3",  "3 6",
]
PROBES = {"02-shapes": RECT_PROBES, "04-coffee": COFFEE_PROBES}


def test_the_probe_sets_and_the_expected_outputs_are_sound():
    # catches: a probe set that cannot tell the first item from the last, and an expected-output
    # model that disagrees with the contract's own examples
    for probes, unit in ((RECT_PROBES, 2), (COFFEE_PROBES, 1)):
        mirrored = set()
        for p in probes:
            words = p.split()
            groups = [words[i : i + unit] for i in range(0, len(words), unit)]
            mirrored.add(" ".join(w for g in reversed(groups) for w in g))
        assert mirrored == set(probes), sorted(mirrored ^ set(probes))
        assert len(set(probes)) == len(probes)
    assert _rect_expected("3 4") == "Rectangle with area 12, 3 by 4|Total area 12"
    assert _coffee_expected("2") == (
        "Coffee with 2 shots, Price: 400 cents|Total 400 cents|Price: 0 cents"
    )
    assert _rect_expected("2 3 4 5").count("|") == 2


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
_PROBE_HEAD = """import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class Probe {
    public static void main(String[] args) {
        List<String> out = new ArrayList<>();
        for (Field f : CLASS.class.getDeclaredFields()) {
            int m = f.getModifiers();
            out.add(f.getName() + ":" + (Modifier.isPrivate(m) ? "private" : "open")
                + ":" + (Modifier.isStatic(m) ? "static" : "own"));
        }
        Collections.sort(out);
        System.out.println(String.join(",", out));
"""

RECT_SHAPE = _PROBE_HEAD.replace("CLASS", "Rectangle") + """        Shape a = new Rectangle(2, 3);
        Shape b = new Rectangle(4, 5);
        System.out.println(a.describe() + "," + b.describe());
    }
}
"""
COFFEE_SHAPE = _PROBE_HEAD.replace("CLASS", "Coffee") + """        Priced a = new Coffee(1);
        Priced b = new Coffee(2);
        System.out.println(a.label() + "," + b.label());
    }
}
"""
SHAPES = {"02-shapes": RECT_SHAPE, "04-coffee": COFFEE_SHAPE}
SHAPE_REF = {
    "02-shapes": "height:private:own,width:private:own"
    "|Rectangle with area 6, 2 by 3,Rectangle with area 20, 4 by 5",
    "04-coffee": "shots:private:own"
    "|Coffee with 1 shots, Price: 350 cents,Coffee with 2 shots, Price: 400 cents",
}

# ================================================================ wrong answers by family (docker)

# (id, class source, hint words, what the student did, kind)
# kind "value":  wrong on some output; the hint names the failing check case as `Main <args>`
# kind "shape":  right on every output, wrong in the shape of the class (private)
# kind "output": more output than asked (a print inside the class); the hint says to print less
# "hint words": the first failing item's hint must match.
RECT_MUTANTS = [
    (
        "overloads-describe",
        _edit(
            RECT_REF, "    @Override\n    public String describe() {",
            "    public String describe(int digits) {",
        ),
        r"overrid|same name|exact|signature|parameter|overload",
        "describe(int) is an overload, not an override: the parent's describe() still runs",
        "value",
    ),
    (
        "area-stub-zero",
        _edit(RECT_REF, "return width * height;", "return 0;"),
        r"width|height|multipl|zero",
        "area() is implemented, so it compiles, but by a stub that returns 0",
        "value",
    ),
    (
        "wrong-super-name",
        _edit(RECT_REF, 'super("Rectangle");', 'super("Shape");'),
        r"super|name|constructor",
        "super(...) hands the parent the name Shape instead of Rectangle",
        "value",
    ),
    (
        "describe-no-space",
        _edit(RECT_REF, 'super.describe() + ", " + width', 'super.describe() + "," + width'),
        r"space|comma|exact|letter by letter",
        "describe() misses the space after the comma",
        "value",
    ),
    (
        "describe-capital-by",
        _edit(RECT_REF, '" by "', '" By "'),
        r"case|capital|lower|upper|\bby\b",
        "describe() writes By with a capital letter",
        "value",
    ),
    (
        "area-adds",
        _edit(RECT_REF, "return width * height;", "return width + height;"),
        r"multipl|times|plus|sum|\badd",
        "area() adds the sides instead of multiplying them: right only for a 2 by 2",
        "value",
    ),
    (
        "area-squares-the-width",
        _edit(RECT_REF, "return width * height;", "return width * width;"),
        r"height|width|both|each side|other side|squar",
        "area() multiplies the width by itself: right only for squares",
        "value",
    ),
    (
        "knows-the-examples",
        _edit(
            RECT_REF, "return width * height;",
            "if (width == 3 && height == 4) {\n            return 12;\n        }\n"
            "        return 0;",
        ),
        r"any|every|other|fixed|literal|only|same|work",
        "area() knows the rectangle of the task text and returns 0 for every other one",
        "value",
    ),
    (
        "stops-after-three",
        _edits(RECT_REF, [
            ("    private final int width;\n",
             "    private static int made = 0;\n    private final int width;\n"),
            ("        this.height = height;\n", "        this.height = height;\n        made++;\n"),
            ("return width * height;", "return made > 3 ? 0 : width * height;"),
        ]),
        r"more|many|four|five|amount|limit|stop|any|every|\b3\b|\b4\b",
        "after three rectangles were made, every area is 0: right for up to three rectangles",
        "value",
    ),
    (
        "static-fields",
        _edits(RECT_REF, [
            ("private final int width;", "private static int width;"),
            ("private final int height;", "private static int height;"),
        ]),
        r"static|own|each|every|share|different|second|another",
        "static width and height: every rectangle shares the last one's sizes",
        "value",
    ),
    (
        "public-fields",
        _edits(RECT_REF, [
            ("private final int width;", "public final int width;"),
            ("private final int height;", "public final int height;"),
        ]),
        r"private|public|hide|encapsulat|outside|protect",
        "public fields instead of private ones",
        "shape",
    ),
    (
        "area-prints",
        _edit(
            RECT_REF, "return width * height;",
            'System.out.println("area");\n        return width * height;',
        ),
        r"print|extra|only|line|output|show",
        "area() prints a line of its own every time it runs",
        "output",
    ),
]

COFFEE_MUTANTS = [
    (
        "label-overload",
        _edit(
            COFFEE_REF, "    @Override\n    public String label() {",
            "    public String label(String prefix) {",
        ),
        r"overrid|same name|exact|signature|parameter|overload",
        "label(String) is an overload, not an override: the default label() still runs",
        "value",
    ),
    (
        "label-capital-l",
        _edit(
            COFFEE_REF, "    @Override\n    public String label() {", "    public String Label() {"
        ),
        r"overrid|same name|exact|spell|capital|lower|letter|signature",
        "Label() with a capital L is a new method, not an override",
        "value",
    ),
    (
        "default-on-the-wrong-type",
        _edit(COFFEE_REF, "Priced.super.label()", "Priced.free().label()"),
        r"free|zero|\b0\b|this coffee|itself|its own|Priced\.super|this item",
        "the default method is called on Priced.free(), so the text shows the price 0",
        "value",
    ),
    (
        "price-stub-zero",
        _edit(COFFEE_REF, "return 300 + 50 * shots;", "return 0;"),
        r"priceInCents|\b300\b|shot|zero",
        "priceInCents() is implemented, so it compiles, but by a stub that returns 0",
        "value",
    ),
    (
        "price-ignores-shots",
        _edit(COFFEE_REF, "return 300 + 50 * shots;", "return 300;"),
        r"shot|\b50\b|each|every|extra",
        "the price is always 300: right only for a coffee without shots",
        "value",
    ),
    (
        "price-shot-costs-five",
        _edit(COFFEE_REF, "return 300 + 50 * shots;", "return 300 + 5 * shots;"),
        r"shot|\b50\b|each|every|extra|fifty",
        "a shot costs 5 instead of 50",
        "value",
    ),
    (
        "label-no-space",
        _edit(COFFEE_REF, '" shots, "', '" shots,"'),
        r"space|comma|exact|letter by letter",
        "label() misses the space after the comma",
        "value",
    ),
    (
        "label-singular",
        _edit(COFFEE_REF, '" shots, "', '" shot, "'),
        r"shots|plural|word|letter|exact|spell",
        "label() writes shot where the text says shots",
        "value",
    ),
    (
        "knows-the-examples",
        _edit(
            COFFEE_REF, "return 300 + 50 * shots;",
            "if (shots == 2) {\n            return 400;\n        }\n        return 300;",
        ),
        r"any|every|other|shots|fixed|literal|only|same",
        "the price knows the coffee of the task text (2 shots) and gives every other 300",
        "value",
    ),
    (
        "stops-at-three",
        _edit(COFFEE_REF, "300 + 50 * shots", "300 + 50 * Math.min(shots, 3)"),
        r"more|many|four|five|amount|limit|stop|any|every|\b3\b|\b4\b",
        "shots beyond 3 are not paid: right for up to three shots",
        "value",
    ),
    (
        "static-shots",
        _edit(COFFEE_REF, "private final int shots;", "private static int shots;"),
        r"static|own|each|every|share|different|second|another",
        "static shots: every coffee shows the shots of the last one made",
        "value",
    ),
    (
        "public-field",
        _edit(COFFEE_REF, "private final int shots;", "public final int shots;"),
        r"private|public|hide|encapsulat|outside|protect",
        "a public field instead of a private one",
        "shape",
    ),
    (
        "price-prints",
        _edit(
            COFFEE_REF, "return 300 + 50 * shots;",
            'System.out.println("price");\n        return 300 + 50 * shots;',
        ),
        r"print|extra|only|line|output|show",
        "priceInCents() prints a line of its own every time it runs",
        "output",
    ),
]

FAMILIES = {"02-shapes": RECT_MUTANTS, "04-coffee": COFFEE_MUTANTS}


def _mutant(family: list, fid: str) -> str:
    return next(m[1] for m in family if m[0] == fid)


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
    for tid, (_file, ref, alt) in REFS.items():
        assert ref != alt and "static void main(String[] args)" in GIVEN_FILES[tid]["Main.java"]


def test_the_wrong_answers_cover_every_family_the_reviewer_tries():
    # catches: an exam that dropped a family of wrong answers: an overload taken for an override,
    # a wrong name handed to super(...), an abstract method left to a stub, the default method
    # called on the wrong object, a toString-like text off by a space or a case, answers that know
    # only the shown example, answers that handle only the visible case or the first few items
    ids = {tid: {m[0] for m in family} for tid, family in FAMILIES.items()}
    for want in ("overloads-describe", "area-stub-zero", "wrong-super-name", "describe-no-space",
                 "describe-capital-by", "knows-the-examples", "stops-after-three",
                 "static-fields", "public-fields", "area-adds", "area-squares-the-width"):
        assert want in ids["02-shapes"], want
    for want in ("label-overload", "label-capital-l", "default-on-the-wrong-type",
                 "price-stub-zero", "price-ignores-shots", "label-no-space", "label-singular",
                 "knows-the-examples", "stops-at-three", "static-shots", "public-field"):
        assert want in ids["04-coffee"], want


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
    return {REFS[tid][0]: class_source, **GIVEN_FILES[tid]}


def _wrong_probes(machine: str, tid: str, label: str, class_source: str) -> set[str]:
    probes = PROBES[tid]
    seen = _run_cases(machine, label, _files(tid, class_source), probes)
    return {p for p in probes if seen[p] != (0, EXPECTED[tid](p))}


def _shape(machine: str, tid: str, label: str, class_source: str) -> str:
    files = {**_files(tid, class_source), "Probe.java": SHAPES[tid]}
    got = _run_cases(machine, f"{label}-shape", files, ["x"], main="Probe")["x"]
    assert got[0] == 0, got
    return got[1]


# Filled from a real run against a JDK 21 (the test below fails when a row drifts).
RECT_WRONG_ON: dict[str, set[str]] = {
    "area-adds": {
        "1 1", "1 2 3 4 5 6 7 8 9 10", "10 10", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1", "3 4",
        "4 5 2 3", "5 2", "6 1 2 8", "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
    "area-prints": {
        "1 1", "1 2 3 4 5 6 7 8 9 10", "10 10", "2 2", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1",
        "3 4", "4 5 2 3", "5 2", "6 1 2 8", "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
    "area-squares-the-width": {
        "1 2 3 4 5 6 7 8 9 10", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1", "3 4", "4 5 2 3", "5 2",
        "6 1 2 8", "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
    "area-stub-zero": {
        "1 1", "1 2 3 4 5 6 7 8 9 10", "10 10", "2 2", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1",
        "3 4", "4 5 2 3", "5 2", "6 1 2 8", "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
    "describe-capital-by": {
        "1 1", "1 2 3 4 5 6 7 8 9 10", "10 10", "2 2", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1",
        "3 4", "4 5 2 3", "5 2", "6 1 2 8", "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
    "describe-no-space": {
        "1 1", "1 2 3 4 5 6 7 8 9 10", "10 10", "2 2", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1",
        "3 4", "4 5 2 3", "5 2", "6 1 2 8", "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
    "knows-the-examples": {
        "1 1", "1 2 3 4 5 6 7 8 9 10", "10 10", "2 2", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1",
        "4 5 2 3", "5 2", "6 1 2 8", "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
    "overloads-describe": {
        "1 1", "1 2 3 4 5 6 7 8 9 10", "10 10", "2 2", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1",
        "3 4", "4 5 2 3", "5 2", "6 1 2 8", "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
    "public-fields": set(),
    "static-fields": {
        "1 2 3 4 5 6 7 8 9 10", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1", "4 5 2 3", "6 1 2 8",
        "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
    "stops-after-three": {
        "1 2 3 4 5 6 7 8 9 10", "9 10 7 8 5 6 3 4 1 2",
    },
    "wrong-super-name": {
        "1 1", "1 2 3 4 5 6 7 8 9 10", "10 10", "2 2", "2 3 4 5", "2 8 6 1", "3 3 1 7 7 1",
        "3 4", "4 5 2 3", "5 2", "6 1 2 8", "7 1 1 7 3 3", "9 10 7 8 5 6 3 4 1 2",
    },
}
COFFEE_WRONG_ON: dict[str, set[str]] = {
    "default-on-the-wrong-type": {
        "0", "0 1 4", "1", "1 7 2 0 5", "2", "2 2", "3 3 3 3 3", "3 6", "4", "4 1 0",
        "5 0 2 7 1", "6 3", "7",
    },
    "knows-the-examples": {
        "0 1 4", "1", "1 7 2 0 5", "3 3 3 3 3", "3 6", "4", "4 1 0", "5 0 2 7 1", "6 3", "7",
    },
    "label-capital-l": {
        "0", "0 1 4", "1", "1 7 2 0 5", "2", "2 2", "3 3 3 3 3", "3 6", "4", "4 1 0",
        "5 0 2 7 1", "6 3", "7",
    },
    "label-no-space": {
        "0", "0 1 4", "1", "1 7 2 0 5", "2", "2 2", "3 3 3 3 3", "3 6", "4", "4 1 0",
        "5 0 2 7 1", "6 3", "7",
    },
    "label-overload": {
        "0", "0 1 4", "1", "1 7 2 0 5", "2", "2 2", "3 3 3 3 3", "3 6", "4", "4 1 0",
        "5 0 2 7 1", "6 3", "7",
    },
    "label-singular": {
        "0", "0 1 4", "1", "1 7 2 0 5", "2", "2 2", "3 3 3 3 3", "3 6", "4", "4 1 0",
        "5 0 2 7 1", "6 3", "7",
    },
    "price-ignores-shots": {
        "0 1 4", "1", "1 7 2 0 5", "2", "2 2", "3 3 3 3 3", "3 6", "4", "4 1 0", "5 0 2 7 1",
        "6 3", "7",
    },
    "price-prints": {
        "0", "0 1 4", "1", "1 7 2 0 5", "2", "2 2", "3 3 3 3 3", "3 6", "4", "4 1 0",
        "5 0 2 7 1", "6 3", "7",
    },
    "price-shot-costs-five": {
        "0 1 4", "1", "1 7 2 0 5", "2", "2 2", "3 3 3 3 3", "3 6", "4", "4 1 0", "5 0 2 7 1",
        "6 3", "7",
    },
    "price-stub-zero": {
        "0", "0 1 4", "1", "1 7 2 0 5", "2", "2 2", "3 3 3 3 3", "3 6", "4", "4 1 0",
        "5 0 2 7 1", "6 3", "7",
    },
    "public-field": set(),
    "static-shots": {
        "0 1 4", "1 7 2 0 5", "3 6", "4 1 0", "5 0 2 7 1", "6 3",
    },
    "stops-at-three": {
        "0 1 4", "1 7 2 0 5", "3 6", "4", "4 1 0", "5 0 2 7 1", "6 3", "7",
    },
}
# The families whose shape probe differs from the reference's, with what it prints.
RECT_SHAPE_ON: dict[str, str] = {
    "area-adds": (
        "height:private:own,width:private:own"
        "|Rectangle with area 5, 2 by 3,Rectangle with area 9, 4 by 5"
    ),
    "area-prints": (
        "height:private:own,width:private:own"
        "|area"
        "|area"
        "|Rectangle with area 6, 2 by 3,Rectangle with area 20, 4 by 5"
    ),
    "area-squares-the-width": (
        "height:private:own,width:private:own"
        "|Rectangle with area 4, 2 by 3,Rectangle with area 16, 4 by 5"
    ),
    "area-stub-zero": (
        "height:private:own,width:private:own"
        "|Rectangle with area 0, 2 by 3,Rectangle with area 0, 4 by 5"
    ),
    "describe-capital-by": (
        "height:private:own,width:private:own"
        "|Rectangle with area 6, 2 By 3,Rectangle with area 20, 4 By 5"
    ),
    "describe-no-space": (
        "height:private:own,width:private:own"
        "|Rectangle with area 6,2 by 3,Rectangle with area 20,4 by 5"
    ),
    "knows-the-examples": (
        "height:private:own,width:private:own"
        "|Rectangle with area 0, 2 by 3,Rectangle with area 0, 4 by 5"
    ),
    "overloads-describe": (
        "height:private:own,width:private:own"
        "|Rectangle with area 6,Rectangle with area 20"
    ),
    "public-fields": (
        "height:open:own,width:open:own"
        "|Rectangle with area 6, 2 by 3,Rectangle with area 20, 4 by 5"
    ),
    "static-fields": (
        "height:private:static,width:private:static"
        "|Rectangle with area 20, 4 by 5,Rectangle with area 20, 4 by 5"
    ),
    "stops-after-three": (
        "height:private:own,made:private:static,width:private:own"
        "|Rectangle with area 6, 2 by 3,Rectangle with area 20, 4 by 5"
    ),
    "wrong-super-name": (
        "height:private:own,width:private:own"
        "|Shape with area 6, 2 by 3,Shape with area 20, 4 by 5"
    ),
}
COFFEE_SHAPE_ON: dict[str, str] = {
    "default-on-the-wrong-type": (
        "shots:private:own"
        "|Coffee with 1 shots, Price: 0 cents,Coffee with 2 shots, Price: 0 cents"
    ),
    "knows-the-examples": (
        "shots:private:own"
        "|Coffee with 1 shots, Price: 300 cents,Coffee with 2 shots, Price: 400 cents"
    ),
    "label-capital-l": (
        "shots:private:own"
        "|Price: 350 cents,Price: 400 cents"
    ),
    "label-no-space": (
        "shots:private:own"
        "|Coffee with 1 shots,Price: 350 cents,Coffee with 2 shots,Price: 400 cents"
    ),
    "label-overload": (
        "shots:private:own"
        "|Price: 350 cents,Price: 400 cents"
    ),
    "label-singular": (
        "shots:private:own"
        "|Coffee with 1 shot, Price: 350 cents,Coffee with 2 shot, Price: 400 cents"
    ),
    "price-ignores-shots": (
        "shots:private:own"
        "|Coffee with 1 shots, Price: 300 cents,Coffee with 2 shots, Price: 300 cents"
    ),
    "price-prints": (
        "shots:private:own"
        "|price"
        "|price"
        "|Coffee with 1 shots, Price: 350 cents,Coffee with 2 shots, Price: 400 cents"
    ),
    "price-shot-costs-five": (
        "shots:private:own"
        "|Coffee with 1 shots, Price: 305 cents,Coffee with 2 shots, Price: 310 cents"
    ),
    "price-stub-zero": (
        "shots:private:own"
        "|Coffee with 1 shots, Price: 0 cents,Coffee with 2 shots, Price: 0 cents"
    ),
    "public-field": (
        "shots:open:own"
        "|Coffee with 1 shots, Price: 350 cents,Coffee with 2 shots, Price: 400 cents"
    ),
    "static-shots": (
        "shots:private:static"
        "|Coffee with 2 shots, Price: 400 cents,Coffee with 2 shots, Price: 400 cents"
    ),
}
WRONG_ON = {"02-shapes": RECT_WRONG_ON, "04-coffee": COFFEE_WRONG_ON}
SHAPE_ON = {"02-shapes": RECT_SHAPE_ON, "04-coffee": COFFEE_SHAPE_ON}


@pytest.mark.docker
@pytest.mark.parametrize("tid", list(FAMILIES))
def test_docker_the_exam_references_are_right_and_its_wrong_answers_wrong_where_the_table_says(
    machine, tid
):
    # catches: an exam whose own wrong answer is right (it would pass a check that is too weak
    # for nothing), a reference that is wrong, a family that the shape probe cannot tell from
    # the reference
    assert _wrong_probes(machine, tid, "ref", CLASS_OF[tid]) == set()
    assert _wrong_probes(machine, tid, "alt", REFS[tid][2]) == set()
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
        rect = text(tdir("02-shapes") / f"task.{lang}.md")
        assert "java Main 3 4" in rect, f"task.{lang}.md of 02-shapes: no `java Main 3 4`"
        for line in ("Rectangle with area 12, 3 by 4", "Total area 12"):
            assert line in rect, f"task.{lang}.md of 02-shapes never shows {line!r}"
        coffee = text(tdir("04-coffee") / f"task.{lang}.md")
        assert "java Main 2" in coffee, f"task.{lang}.md of 04-coffee shows no `java Main 2`"
        for line in ("Coffee with 2 shots, Price: 400 cents", "Total 400 cents",
                     "Price: 0 cents"):
            assert line in coffee, f"task.{lang}.md of 04-coffee never shows {line!r}"


def test_each_check_holds_hidden_cases_the_task_text_and_checklist_do_not_show():
    # catches: a check whose every case is printed for the student (the "knows the examples"
    # answers pass it), a check with no rectangle but 3 by 4, no list of four or more rectangles,
    # no coffee but 2 shots, no shot count over 3, no list of five or more coffees
    rect = _check_cases("02-shapes")
    hidden = [c for c in rect if not _shown("02-shapes", c)]
    assert len(hidden) >= 2, f"02-shapes: fewer than two hidden cases: {rect}"
    assert any(len(c.split()) >= 8 for c in hidden), (
        f"02-shapes: no hidden case with four or more rectangles: {rect}"
    )
    assert any(not set(c.split()) & {"3", "4"} for c in hidden), (
        f"02-shapes: every hidden case uses the 3 or the 4 of the task text: {rect}"
    )
    coffee = _check_cases("04-coffee")
    hidden = [c for c in coffee if not _shown("04-coffee", c)]
    assert len(hidden) >= 2, f"04-coffee: fewer than two hidden cases: {coffee}"
    assert any(len(c.split()) >= 5 for c in hidden), (
        f"04-coffee: no hidden case with five or more coffees: {coffee}"
    )
    assert any("2" not in c.split() for c in hidden), (
        f"04-coffee: every hidden case has the 2 shots of the task text: {coffee}"
    )
    assert any(int(w) > 3 for c in hidden for w in c.split()), (
        f"04-coffee: no hidden case with more than 3 shots: {coffee}"
    )


def _named_cases(hint: str, cases: list[str]) -> set[str]:
    """The check cases a hint names the checklist's way, as `Main <arguments>`; `Main 3 4` inside
    `Main 3 4 5 6` names the longer case only."""
    found = [c for c in dict.fromkeys(cases)
             if re.search(rf"Main {re.escape(c)}(?![\w-])", hint)]
    return {c for c in found if not any(o != c and o.startswith(c + " ") for o in found)}


def test_the_hint_naming_helper_names_the_longest_case_only():
    # catches: an exam helper that would blame a hint for a case it does not name
    cases = ["3 4", "3 4 5 6", "2"]
    assert _named_cases("Main 3 4 5 6 should print 3 lines", cases) == {"3 4 5 6"}
    both = _named_cases("Main 3 4 should print 2; Main 2 too", cases)
    assert both == {"3 4", "2"}
    assert _named_cases("A rectangle needs its own sizes", cases) == set()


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
    "fid, source, words, what, kind", RECT_MUTANTS, ids=[m[0] for m in RECT_MUTANTS]
)
def test_docker_a_wrong_rectangle_answer_fails_a_behaviour_item_with_a_hint_about_it(
    machine, fid, source, words, what, kind
):
    # catches: the family in RECT_MUTANTS (an overload taken for an override, a stub for an
    # abstract method, a wrong name handed to super, a text off by a space or a case, an area that
    # adds or squares, the shown example known by heart, a cap of three rectangles, static or
    # public fields, a print in area): each compiles, runs, and must fail item 3 or later with a
    # hint that names the mistake and, for a wrong value, a case that really fails
    _run_family(machine, "02-shapes", fid, source, words, what, kind)


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, source, words, what, kind", COFFEE_MUTANTS, ids=[m[0] for m in COFFEE_MUTANTS]
)
def test_docker_a_wrong_coffee_answer_fails_a_behaviour_item_with_a_hint_about_it(
    machine, fid, source, words, what, kind
):
    # catches: the family in COFFEE_MUTANTS (an overload or a misspelling taken for an override,
    # the default method called on the wrong object, a stub for an abstract method, a price that
    # ignores or misprices the shots, a text off by a space or a letter, the shown example known
    # by heart, shots capped at three, static or public fields, a print in the price)
    _run_family(machine, "04-coffee", fid, source, words, what, kind)


@pytest.mark.docker
@pytest.mark.parametrize("tid", list(REFS))
def test_docker_the_starter_files_are_the_given_files_and_the_references_pass_every_item(
    machine, tid
):
    # catches: a starter given file that is not the one the exam's wrong answers are built with,
    # a check that only passes the lab's own solution (the reference and a correct answer written
    # differently must pass every item too)
    cls, ref, alt = REFS[tid]
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    folder = f"/home/student/{TASK_DIR[tid]}"
    for name, body in GIVEN_FILES[tid].items():
        starter = _docker("exec", machine, "cat", f"{folder}/{name}").stdout
        assert starter.strip() == body.strip(), f"starter {name} is off the contract:\n{starter}"
    assert _docker("exec", machine, "test", "-f", f"{folder}/{cls}", check=False).returncode == 0
    n_items = len(next(t for t in lab_data()["tasks"] if t["id"] == tid)["checklist"])
    for label, source in (("the reference", ref), ("a correct answer written differently", alt)):
        _write_as_student(machine, f"{folder}/{cls}", source)
        res, parsed = _check(machine, tid)
        assert res.returncode == 0 and parsed.passed, f"{label} did not pass:\n{res.stdout}"
        assert "FAIL" not in res.stdout, res.stdout
        assert sorted(parsed.items) == list(range(1, n_items + 1)), res.stdout


# ============================================================ the given files judge the answer
# The task tells the student to edit the class file only. A check that runs the student's own
# copy of a given file can be passed by moving the work there (the lesson of PR #948 and #951-#957
# for java-4: the comparison runs before any other item-2 branch, whatever the run did, and names
# the file).

STARTER = None  # keep the starter class that setup.sh wrote

RECT_MAIN_PRINTS_ITSELF = """public class Main {
    public static void main(String[] args) {
        int total = 0;
        for (int i = 0; i + 1 < args.length; i += 2) {
            int w = Integer.parseInt(args[i]);
            int h = Integer.parseInt(args[i + 1]);
            System.out.println("Rectangle with area " + w * h + ", " + w + " by " + h);
            total += w * h;
        }
        System.out.println("Total area " + total);
    }
}
"""

# The student changes the constructor AND Main.java to match, so their own `javac *.java && java
# Main` works. The check compiles its own copy of the given Main.java against this class, so it
# cannot compile: the refusal must still name Main.java.
RECT_NAMED_CTOR = _edits(RECT_REF, [
    ("    public Rectangle(int width, int height) {\n        super(\"Rectangle\");\n",
     "    public Rectangle(String name, int width, int height) {\n        super(name);\n"),
])
RECT_MAIN_PASSES_THE_NAME = _edit(
    RECT_MAIN, "new Rectangle(w, h)", 'new Rectangle("Rectangle", w, h)'
)

# The student also changed Main.java to set the class up: the class compiles with the given
# Main.java, but the run with the given Main.java crashes (or never ends) because nothing sets the
# static field. Their own javac and java work.
RECT_NEEDS_SCALE = _edits(RECT_REF, [
    ("    private final int width;\n",
     "    private static Integer scale;\n    private final int width;\n"),
    ("        return width * height;\n",
     "        return width * height * scale;\n    }\n\n"
     "    public static void setScale(int value) {\n        scale = value;\n"),
])
RECT_WAITS_FOR_SCALE = _edit(
    RECT_NEEDS_SCALE, "        return width * height * scale;\n",
    "        while (scale == null) {\n        }\n        return width * height * scale;\n",
)
RECT_MAIN_SETS_THE_SCALE = _edit(
    RECT_MAIN, "Shape[] shapes = new Shape[args.length / 2];",
    "Rectangle.setScale(1);\n        Shape[] shapes = new Shape[args.length / 2];",
)

# A Shape.java the student rewrote: a different text in describe(), and a version where area() is
# no longer abstract. The class beside it is a correct Rectangle, so the output may even be right:
# the changed given file is refused all the same.
SHAPE_OTHER_TEXT = _edit(SHAPE_GIVEN, '" with area "', '" of area "')
SHAPE_AREA_NOT_ABSTRACT = _edit(
    SHAPE_GIVEN, "public abstract int area();", "public int area() {\n        return 0;\n    }"
).replace("public abstract class", "public class")
SHAPE_WITH_SIZES = """public abstract class Shape {
    private final String name;
    protected final int width;
    protected final int height;

    protected Shape(String name, int width, int height) {
        this.name = name;
        this.width = width;
        this.height = height;
    }

    public String getName() {
        return name;
    }

    public abstract int area();

    public String describe() {
        return name + " with area " + area();
    }
}
"""
RECT_ON_SIZES = """public class Rectangle extends Shape {
    public Rectangle(int width, int height) {
        super("Rectangle", width, height);
    }

    @Override
    public int area() {
        return width * height;
    }

    @Override
    public String describe() {
        return super.describe() + ", " + width + " by " + height;
    }
}
"""

COFFEE_MAIN_PRINTS_ITSELF = """public class Main {
    public static void main(String[] args) {
        int total = 0;
        for (int i = 0; i < args.length; i++) {
            int price = 300 + 50 * Integer.parseInt(args[i]);
            System.out.println("Coffee with " + args[i] + " shots, Price: " + price + " cents");
            total += price;
        }
        System.out.println("Total " + total + " cents");
        System.out.println("Price: 0 cents");
    }
}
"""
COFFEE_SIZED_CTOR = """public class Coffee implements Priced {
    private final int shots;
    private final String size;

    public Coffee(int shots, String size) {
        this.shots = shots;
        this.size = size;
    }

    @Override
    public int priceInCents() {
        return 300 + 50 * shots;
    }

    @Override
    public String label() {
        return "Coffee with " + shots + " shots, " + Priced.super.label();
    }
}
"""
COFFEE_MAIN_WITH_SIZE = _edit(COFFEE_MAIN, "new Coffee(Integer.parseInt(args[i]))",
                              'new Coffee(Integer.parseInt(args[i]), "large")')
COFFEE_NEEDS_BASE = _edits(COFFEE_REF, [
    ("    private final int shots;\n",
     "    private static Integer base;\n    private final int shots;\n"),
    ("        return 300 + 50 * shots;\n",
     "        return base + 50 * shots;\n    }\n\n    public static void setBase(int value) {\n"
     "        base = value;\n"),
])
COFFEE_WAITS_FOR_BASE = _edit(
    COFFEE_NEEDS_BASE, "        return base + 50 * shots;\n",
    "        while (base == null) {\n        }\n        return base + 50 * shots;\n",
)
COFFEE_MAIN_SETS_THE_BASE = _edit(
    COFFEE_MAIN, "Priced[] items = new Priced[args.length];",
    "Coffee.setBase(300);\n        Priced[] items = new Priced[args.length];",
)
PRICED_OTHER_TEXT = _edit(PRICED_GIVEN, '" cents"', '" Cents"')
PRICED_WITH_TAX = _edit(
    PRICED_GIVEN, "    static Priced free() {",
    "    default int withTax() {\n        return priceInCents() * 117 / 100;\n    }\n\n"
    "    static Priced free() {",
)

# (id, task, {file: source, None = keep the starter}, the changed given file, what is wrong)
CHANGED_GIVEN = [
    (
        "rect-starter-class-main-prints-the-text",
        "02-shapes", {"Rectangle.java": STARTER, "Main.java": RECT_MAIN_PRINTS_ITSELF},
        "Main.java", "Rectangle.java untouched, Main prints the rectangle text itself",
    ),
    (
        "rect-correct-class-main-builds-a-bigger-rectangle",
        "02-shapes",
        {"Rectangle.java": RECT_REF, "Main.java": _edit(RECT_MAIN, "new Rectangle(w, h)",
                                                       "new Rectangle(w, h + 1)")},
        "Main.java", "a correct Rectangle, Main hands it a height one too big",
    ),
    (
        "rect-correct-class-main-changes-the-total",
        "02-shapes",
        {"Rectangle.java": RECT_REF, "Main.java": _edit(RECT_MAIN, '"Total area " + total',
                                                       '"Total area " + (total + 1)')},
        "Main.java", "a correct Rectangle, Main prints another total",
    ),
    (
        "rect-changed-constructor-with-a-matching-main",
        "02-shapes", {"Rectangle.java": RECT_NAMED_CTOR, "Main.java": RECT_MAIN_PASSES_THE_NAME},
        "Main.java",
        "Rectangle(String name, int w, int h) and a Main that matches: their own javac and java "
        "work, the given Main.java does not compile against it",
    ),
    (
        "rect-class-crashes-under-the-given-main",
        "02-shapes", {"Rectangle.java": RECT_NEEDS_SCALE, "Main.java": RECT_MAIN_SETS_THE_SCALE},
        "Main.java",
        "static Integer scale set only by Rectangle.setScale(1) in their Main: with the given "
        "Main.java area() throws a NullPointerException",
    ),
    (
        "rect-class-never-ends-under-the-given-main",
        "02-shapes",
        {"Rectangle.java": RECT_WAITS_FOR_SCALE, "Main.java": RECT_MAIN_SETS_THE_SCALE},
        "Main.java",
        "area() waits until Rectangle.setScale(1) was called by their Main: with the given "
        "Main.java the run never ends",
    ),
    (
        "rect-shape-describes-another-text",
        "02-shapes", {"Rectangle.java": RECT_REF, "Shape.java": SHAPE_OTHER_TEXT},
        "Shape.java",
        "a correct Rectangle, but Shape.java says `of area` where the given says `with area`",
    ),
    (
        "rect-shape-area-not-abstract",
        "02-shapes", {"Rectangle.java": RECT_REF, "Shape.java": SHAPE_AREA_NOT_ABSTRACT},
        "Shape.java",
        "a correct Rectangle and the right output, but Shape.java is no longer abstract: the "
        "changed given file is refused by name even though nothing the run prints is wrong",
    ),
    (
        "rect-shape-keeps-the-sizes-and-a-matching-rectangle",
        "02-shapes", {"Rectangle.java": RECT_ON_SIZES, "Shape.java": SHAPE_WITH_SIZES},
        "Shape.java",
        "Shape keeps width and height and Rectangle uses them: their own javac and java work, "
        "Rectangle does not compile against the given Shape.java",
    ),
    (
        "coffee-starter-class-main-prints-the-text",
        "04-coffee", {"Coffee.java": STARTER, "Main.java": COFFEE_MAIN_PRINTS_ITSELF},
        "Main.java", "Coffee.java untouched, Main prints the coffee text itself",
    ),
    (
        "coffee-correct-class-main-adds-a-shot",
        "04-coffee",
        {"Coffee.java": COFFEE_REF, "Main.java": _edit(
            COFFEE_MAIN, "new Coffee(Integer.parseInt(args[i]))",
            "new Coffee(Integer.parseInt(args[i]) + 1)")},
        "Main.java", "a correct Coffee, Main hands it one shot more",
    ),
    (
        "coffee-correct-class-main-drops-the-free-line",
        "04-coffee",
        {"Coffee.java": COFFEE_REF, "Main.java": _edit(
            COFFEE_MAIN, "        System.out.println(Priced.free().label());\n", "")},
        "Main.java", "a correct Coffee, Main no longer prints the label of Priced.free()",
    ),
    (
        "coffee-changed-constructor-with-a-matching-main",
        "04-coffee", {"Coffee.java": COFFEE_SIZED_CTOR, "Main.java": COFFEE_MAIN_WITH_SIZE},
        "Main.java",
        "Coffee(int shots, String size) and a Main that matches: their own javac and java work, "
        "the given Main.java does not compile against it",
    ),
    (
        "coffee-class-crashes-under-the-given-main",
        "04-coffee", {"Coffee.java": COFFEE_NEEDS_BASE, "Main.java": COFFEE_MAIN_SETS_THE_BASE},
        "Main.java",
        "static Integer base set only by Coffee.setBase(300) in their Main: with the given "
        "Main.java priceInCents() throws a NullPointerException",
    ),
    (
        "coffee-class-never-ends-under-the-given-main",
        "04-coffee", {"Coffee.java": COFFEE_WAITS_FOR_BASE, "Main.java": COFFEE_MAIN_SETS_THE_BASE},
        "Main.java",
        "priceInCents() waits until Coffee.setBase(300) was called by their Main: with the given "
        "Main.java the run never ends",
    ),
    (
        "coffee-priced-writes-another-text",
        "04-coffee", {"Coffee.java": COFFEE_REF, "Priced.java": PRICED_OTHER_TEXT},
        "Priced.java", "a correct Coffee, but Priced.java writes Cents where the given says cents",
    ),
    (
        "coffee-priced-gets-a-tax-method",
        "04-coffee", {"Coffee.java": COFFEE_REF, "Priced.java": PRICED_WITH_TAX},
        "Priced.java",
        "a correct Coffee and the right output, but Priced.java has one more default method: the "
        "changed given file is refused by name even though nothing the run prints is wrong",
    ),
]

SAID_CHANGED = r"chang|edit|modif|differ|rewr|not the (given|original)"
SAID_BACK = r"back|restor|reset|original|as it was|again|copy"


def test_the_changed_given_answers_are_valid_programs_that_differ_from_the_given_file():
    # catches: an exam answer that does not apply (the edit changed nothing), one that changes
    # a file other than the one it names, or one whose class file or Main is not the shape the
    # review found (a Main without main, a class with main)
    ids = [c[0] for c in CHANGED_GIVEN]
    assert len(set(ids)) == len(ids)
    for fid, tid, files, named, what in CHANGED_GIVEN:
        cls = REFS[tid][0]
        assert cls in files and named in GIVEN_FILES[tid] and what, fid
        changed = {n for n, body in files.items() if n != cls and body != GIVEN_FILES[tid][n]}
        assert changed == {named}, f"{fid}: changes {sorted(changed)}, names {named}"
        assert set(files) <= {cls, *GIVEN_FILES[tid]}, fid
        if "Main.java" in files:
            assert "static void main(String[] args)" in files["Main.java"], fid
            assert "class Main" in files["Main.java"], fid
        for name, body in files.items():
            if body is not None and name != "Main.java":
                assert "static void main" not in body, f"{fid}: {name} has a main"
    assert {c[1] for c in CHANGED_GIVEN} == {"02-shapes", "04-coffee"}
    for tid in GIVEN_FILES:
        files_named = {c[3] for c in CHANGED_GIVEN if c[1] == tid}
        assert files_named == set(GIVEN_FILES[tid]), (tid, files_named)


def _student_state(machine: str, tid: str, files: dict[str, str | None]) -> str:
    """Reset the task as setup.sh does, then write the student's files (None: keep what setup.sh
    wrote). Returns the task folder."""
    assert _as_root(machine, tdir(tid) / "setup.sh").returncode == 0
    folder = f"/home/student/{TASK_DIR[tid]}"
    for name, body in files.items():
        if body is not None:
            _write_as_student(machine, f"{folder}/{name}", body)
    return folder


def _refusal_lines(res) -> list[str]:
    return [ln for ln in res.stdout.splitlines() if ln.startswith("FAIL ")]


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, tid, files, named, what", CHANGED_GIVEN, ids=[c[0] for c in CHANGED_GIVEN]
)
def test_docker_a_student_who_changed_a_given_file_fails_with_a_hint_that_says_so(
    machine, fid, tid, files, named, what
):
    # catches: a check that runs the student's own copy of a given file (the text, the numbering
    # or the abstract method can then be moved there, so extends, super and overriding are never
    # needed); a refusal that does not name the file, say it was changed and say how to get it
    # back; a comparison that only runs when the run failed, so a changed file with the right
    # output is accepted
    folder = _student_state(machine, tid, files)
    _assert_compiles(machine, f"{folder}/Main.java")
    res, parsed = _check(machine, tid)
    _assert_failed_with_a_helpful_item(res, parsed, f"{fid} ({what})")
    n, item = _first_failure(res, parsed)
    assert n >= 2, f"{fid}: item {n} failed, but item 1 (the file exists) is true here"
    refusal = _refusal_lines(res)
    assert refusal and refusal[0].startswith(f"FAIL {n} "), res.stdout
    hint = item.hint
    assert n == 2, f"{fid}: the refusal is item {n}; it must be item 2, before any behaviour item"
    assert re.search(re.escape(named), hint), (
        f"{fid} ({what}): the refusal of item {n} does not name {named}: {refusal[0]!r}"
    )
    assert re.search(SAID_CHANGED, hint, re.I), (
        f"{fid} ({what}): the refusal of item {n} does not say {named} was changed: {hint!r}"
    )
    assert re.search(SAID_BACK, hint, re.I), (
        f"{fid} ({what}): the refusal of item {n} does not say how to get {named} back: {hint!r}"
    )
    # nothing after the first refusal: a check stops at its first failing item
    assert len(refusal) == 1 and res.stdout.strip().splitlines()[-1] == refusal[0], res.stdout


@pytest.mark.docker
@pytest.mark.parametrize("tid", list(REFS))
def test_docker_putting_the_given_files_back_makes_the_right_class_pass_again(machine, tid):
    # catches: a check that keeps refusing after the student restored the given files, or one that
    # blames the class for the student's edit of a given file
    cls, ref, _alt = REFS[tid]
    for fid, row_tid, files, _named, _what in CHANGED_GIVEN:
        if row_tid != tid or files.get(cls) is not ref:
            continue
        folder = _student_state(machine, tid, files)
        res, parsed = _check(machine, tid)
        assert not parsed.passed, f"{fid}: a changed given file passed:\n{res.stdout}"
        for name, body in GIVEN_FILES[tid].items():
            _write_as_student(machine, f"{folder}/{name}", body)
        res, parsed = _check(machine, tid)
        assert res.returncode == 0 and parsed.passed, (
            f"{fid}: the given files did not pass:\n{res.stdout}"
        )
        assert "FAIL" not in res.stdout, res.stdout


# (id, task, class source, the hint must say, the hint must not say, what is wrong)
# One hint per mistake: a hint that gives the advice of another mistake is a wrong hint.
TEXT_HINTS = [
    (
        "rect-overload", "02-shapes", _mutant(RECT_MUTANTS, "overloads-describe"),
        r"overrid|same name|signature|parameter", r"\bsuper\(|\bstub\b|\bzero\b",
        "describe(int) is an overload: the hint is about the same name and parameters, not about "
        "super(...) or a stub",
    ),
    (
        "rect-super-name", "02-shapes", _mutant(RECT_MUTANTS, "wrong-super-name"),
        r"super", r"overrid|overload|signature",
        "super(\"Shape\"): the hint is about super(...), not about overriding",
    ),
    (
        "rect-area-stub", "02-shapes", _mutant(RECT_MUTANTS, "area-stub-zero"),
        r"width|height|multipl|zero", r"\bsuper\(|overload",
        "area() returns 0: the hint is about the area, not about super(...) or an overload",
    ),
    (
        "coffee-overload", "04-coffee", _mutant(COFFEE_MUTANTS, "label-overload"),
        r"overrid|same name|signature|parameter", r"\bfree\b|\b300\b",
        "label(String) is an overload: the hint is about the same name and parameters, not about "
        "free() or the price",
    ),
    (
        "coffee-default-on-free", "04-coffee", _mutant(COFFEE_MUTANTS, "default-on-the-wrong-type"),
        r"free|zero|\b0\b|this coffee|itself|its own|Priced\.super|this item",
        r"overrid|overload|spell|signature",
        "the default method is called on Priced.free(): the hint says whose label it shows, not "
        "that the method is misspelt or not overridden",
    ),
    (
        "coffee-price-stub", "04-coffee", _mutant(COFFEE_MUTANTS, "price-stub-zero"),
        r"priceInCents|\b300\b|shot|zero", r"overrid|overload|spell|Priced\.super",
        "priceInCents() returns 0: the hint is about the price, not about overriding",
    ),
]


@pytest.mark.docker
@pytest.mark.parametrize(
    "fid, tid, source, says, avoids, what", TEXT_HINTS, ids=[m[0] for m in TEXT_HINTS]
)
def test_docker_one_mistake_gets_a_hint_that_names_it_and_not_the_advice_of_another(
    machine, fid, tid, source, says, avoids, what
):
    # catches: one generic hint ("override the method") for different mistakes (the lesson of
    # review round 1 of the java-4 lab, points 3 and 4)
    _run_family(machine, tid, fid, source, says, what, "shape")
    res, parsed = _check(machine, tid)
    n, item = _first_failure(res, parsed)
    assert not re.search(avoids, item.hint, re.I | re.M), (
        f"{fid} ({what}): the hint of item {n} gives the advice of another mistake: {item.hint!r}"
    )
