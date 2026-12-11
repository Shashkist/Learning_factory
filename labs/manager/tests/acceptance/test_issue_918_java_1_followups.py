"""Acceptance tests for issue #918: java-1 follow-ups (review of #916).

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 7 lab 1 and section 6 P3
(theory) and P5 (checks under 15 s).

Contract fixed by this exam
---------------------------
1. Task `07-same-word` of lab java-1: `check.sh` item 4 must fail four wrong-but-compiling
   answers that pass today, one case at least for each of them: `startsWith && endsWith` (one
   word is the start and the end of the other), a char-sum compare, an anagram (sorted letters)
   test, and "same length, first and last letter". A same-letters-different-order case such as
   `dog god` is one of the cases. The reference solution still passes all four items.
2. Task text and checklist (en and he) say "the same letters in the same order".
3. `theory.en.md` / `theory.he.md` do not picture a class as a box (the theory's box is a
   variable). The English theory says "the whole number `7`" before `int` is explained.
4. Six checks at once of 07-same-word finish in under 15 s each, with the extra cases.

The docker cases carry `@pytest.mark.docker` (CI); they reuse the helpers and fixtures of the
#840 exam, which is loaded from its file and not changed.
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

_E840 = Path(__file__).resolve().parent / "test_issue_840_java_1_lab.py"
_spec = importlib.util.spec_from_file_location("_exam_840_for_918", _E840)
assert _spec and _spec.loader
e840 = importlib.util.module_from_spec(_spec)
sys.modules["_exam_840_for_918"] = e840
_spec.loader.exec_module(e840)

# fixtures of the #840 exam, registered here by name
docker_available = e840.docker_available
java_image = e840.java_image
machine = e840.machine

LAB_DIR = e840.LAB_DIR
TID = "07-same-word"
MAIN = "/home/student/sameword/Main.java"
text = e840.text


def _task_item() -> dict:
    return next(t for t in e840.lab_data()["tasks"] if t["id"] == TID)


# ================================================================ same letters, same order

# English: "the same letters in the same order"; Hebrew: the order is named (same order).
EN_ORDER = re.compile(r"same\s+letters\s+in\s+the\s+same\s+order", re.I)
HE_ORDER = re.compile(r"אותן\s+אותיות[^.\n]{0,30}(?:באותו|באותה)\s+(?:ה)?סדר")


def test_the_task_text_says_the_same_letters_in_the_same_order():
    # catches: a task that still says "exactly the same letters", which lets a student read an
    # anagram (dog god) as the same word
    en = text(LAB_DIR / "tasks" / TID / "task.en.md")
    he = text(LAB_DIR / "tasks" / TID / "task.he.md")
    assert EN_ORDER.search(en), "task.en.md does not say 'the same letters in the same order'"
    assert HE_ORDER.search(he), "task.he.md does not name the order of the letters (אותו סדר)"


def test_the_checklist_says_the_same_letters_in_the_same_order():
    # catches: a checklist item 3 that names only "the same letters" (en and he)
    items = _task_item()["checklist"]
    ens = " ".join(str(i["en"]) for i in items)
    hes = " ".join(str(i["he"]) for i in items)
    assert EN_ORDER.search(ens), f"no checklist item says the same order (en): {ens}"
    assert re.search(r"(?:באותו|באותה)\s+(?:ה)?סדר", hes), (
        f"no checklist item names the order (he): {hes}"
    )


# ================================================================ theory wording


def _class_box(line: str, class_words: str, box: str) -> bool:
    gap = r"[^.\n]{0,40}"
    return bool(
        re.search(rf"(?:{class_words}){gap}(?:{box})|(?:{box}){gap}(?:{class_words})", line, re.I)
    )


def test_theory_does_not_picture_a_class_as_a_box():
    # catches: "a class is a named box of code" (the theory's box is a variable), en and he
    en = text(LAB_DIR / "theory.en.md")
    he = text(LAB_DIR / "theory.he.md")
    for n, line in enumerate(en.splitlines(), start=1):
        assert not _class_box(line, r"\bclass(?:es)?\b", r"\bboxe?s?\b"), (
            f"theory.en.md:{n} pictures a class as a box: {line[:120]}"
        )
    for n, line in enumerate(he.splitlines(), start=1):
        assert not _class_box(line, "מחלק(?:ה|ות|ת)", "קופס(?:ה|א|ות|ת)"), (
            f"theory.he.md:{n} pictures a class as a box: {line[:120]}"
        )


def test_the_box_in_the_theory_is_still_the_variable():
    # catches: fixing the class wording by deleting the variable picture (guards the opposite
    # edit): the variable is still called a box in at least one language
    en = text(LAB_DIR / "theory.en.md")
    he = text(LAB_DIR / "theory.he.md")
    assert re.search(r"\bbox", en, re.I) or re.search("קופס", he), "no box picture is left at all"


def test_english_theory_says_the_whole_number_7_before_int_is_explained():
    # catches: "the int `7`" in the first lesson paragraph, before the word int has a meaning
    en = text(LAB_DIR / "theory.en.md")
    m = re.search(r"the whole number\s+`7`", en)
    assert m, "theory.en.md does not say 'the whole number `7`'"
    first_int = re.search(r"\bint\b", en)
    assert first_int, "theory.en.md never mentions int"
    assert m.start() < first_int.start(), "the word int comes before 'the whole number `7`'"
    assert not re.search(r"the int\s+`7`", en), "theory.en.md still says 'the int `7`'"


# ================================================================ docker: wrong but compiling

SORTED = """import java.util.Arrays;

public class Main {
    static String sorted(String s) {
        char[] c = s.toCharArray();
        Arrays.sort(c);
        return new String(c);
    }

    public static void main(String[] args) {
        System.out.println(sorted(args[0]).equals(sorted(args[1])) ? "same" : "different");
    }
}
"""

CHAR_SUM = """public class Main {
    static int sum(String s) {
        int t = 0;
        for (char c : s.toCharArray()) {
            t += c;
        }
        return t;
    }

    public static void main(String[] args) {
        System.out.println(sum(args[0]) == sum(args[1]) ? "same" : "different");
    }
}
"""

STARTS_ENDS = """public class Main {
    static boolean both(String a, String b) {
        return a.startsWith(b) && a.endsWith(b);
    }

    public static void main(String[] args) {
        boolean same = both(args[0], args[1]) || both(args[1], args[0]);
        System.out.println(same ? "same" : "different");
    }
}
"""

FIRST_LAST = """public class Main {
    public static void main(String[] args) {
        String a = args[0];
        String b = args[1];
        boolean same = a.length() == b.length()
            && a.charAt(0) == b.charAt(0)
            && a.charAt(a.length() - 1) == b.charAt(b.length() - 1);
        System.out.println(same ? "same" : "different");
    }
}
"""

STARTS_ENDS_AB = """public class Main {
    public static void main(String[] args) {
        String a = args[0];
        String b = args[1];
        System.out.println(a.startsWith(b) && a.endsWith(b) ? "same" : "different");
    }
}
"""

STARTS_ENDS_BA = """public class Main {
    public static void main(String[] args) {
        String a = args[0];
        String b = args[1];
        System.out.println(b.startsWith(a) && b.endsWith(a) ? "same" : "different");
    }
}
"""

HASH_CODE = """public class Main {
    public static void main(String[] args) {
        String a = args[0];
        String b = args[1];
        System.out.println(a.hashCode() == b.hashCode() ? "same" : "different");
    }
}
"""

MUTANTS = [
    # (id, source, the wrong implementation the case catches)
    ("anagram", SORTED, "sorted letters equal (dog god)"),
    ("char-sum", CHAR_SUM, "sum of the chars equal (dog god)"),
    ("starts-and-ends", STARTS_ENDS, "one word is the start and the end of the other (aba a)"),
    ("starts-and-ends-a-in-b", STARTS_ENDS_AB, "only a starts and ends with b (a=aba b=a)"),
    ("starts-and-ends-b-in-a", STARTS_ENDS_BA, "only b starts and ends with a (a=a b=aba)"),
    ("hash-code", HASH_CODE, "equal hashCode, a collision pair (Aa BB)"),
    ("length-first-last", FIRST_LAST, "same length, first and last letter (cat cut)"),
]


@pytest.mark.docker
@pytest.mark.parametrize(
    "label, source", [(m[0], m[1]) for m in MUTANTS], ids=[m[0] for m in MUTANTS]
)
def test_docker_a_wrong_but_compiling_same_word_answer_fails_item_4(machine, label, source):
    # catches: the wrong implementation named in MUTANTS; each compiles, passes items 1 to 3 and
    # today's four "different" pairs, and must still fail item 4 with a plain hint
    assert e840._as_root(machine, e840.tdir(TID) / "setup.sh").returncode == 0
    e840._write_as_student(machine, MAIN, source)
    compiled = e840._docker(
        "exec", machine, "su", "-", "student", "-c",
        f"javac -d /tmp/m-{label} /home/student/sameword/Main.java", check=False, timeout=120,
    )
    assert compiled.returncode == 0, f"exam mutant {label} does not compile: {compiled.stderr}"
    res, parsed = e840._check(machine, TID)
    assert res.returncode != 0 and not parsed.passed, (
        f"the {label} answer passed the check:\n{res.stdout}"
    )
    assert parsed.items[3].passed and not parsed.items[4].passed, (
        f"the {label} answer should pass item 3 and fail item 4:\n{res.stdout}"
    )
    e840._assert_failed_with_a_helpful_item(res, parsed, f"the {label} answer")


@pytest.mark.docker
def test_docker_the_reference_solution_still_passes_all_four_items(machine):
    # catches: a stricter check that rejects the right answer (a.equals(b))
    assert e840._as_root(machine, e840.tdir(TID) / "setup.sh").returncode == 0
    assert e840._as_student(machine, e840.tdir(TID) / "solution.sh").returncode == 0
    res, parsed = e840._check(machine, TID)
    assert res.returncode == 0 and parsed.passed, res.stdout
    assert [n for n, i in sorted(parsed.items.items()) if i.passed] == [1, 2, 3, 4], res.stdout


@pytest.mark.docker
def test_docker_item_4_runs_a_same_letters_different_order_pair(machine):
    # catches: a check without a dog/god style pair: an answer that calls two words the same when
    # they hold the same letters in another order must fail item 4 (sorted-letters answer)
    assert e840._as_root(machine, e840.tdir(TID) / "setup.sh").returncode == 0
    e840._write_as_student(machine, MAIN, SORTED)
    res, parsed = e840._check(machine, TID)
    assert not parsed.items[4].passed, f"an anagram answer passed item 4:\n{res.stdout}"


# ================================================================ docker: six at once


def _start_machine(image: str) -> str:
    name = f"lf-exam918-{uuid.uuid4().hex[:10]}"
    e840._docker(
        "run", "-d", "--name", name, "--log-driver", "none", "--network", "none",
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
        image,
    )
    deadline = time.time() + 40
    while time.time() < deadline:
        ready = e840._docker("exec", name, "test", "-f", "/home/student/.bashrc", check=False)
        if ready.returncode == 0:
            return name
        time.sleep(0.5)
    raise AssertionError("the lab container never became ready")


@pytest.mark.docker
def test_docker_six_checks_at_once_of_07_same_word_stay_under_15_seconds(java_image):
    # catches: a check with so many cases (or one JVM per case) that six students pressing
    # "check" together push each other past the 15 s ceiling of spec P5
    names: list[str] = []
    try:
        for _ in range(6):
            names.append(_start_machine(java_image))
        for name in names:
            assert e840._as_root(name, e840.tdir(TID) / "setup.sh").returncode == 0
            assert e840._as_student(name, e840.tdir(TID) / "solution.sh").returncode == 0

        def run(name: str):
            start = time.time()
            res = e840._as_root(name, e840.tdir(TID) / "check.sh", timeout=90)
            return res, time.time() - start

        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(run, names))
        for res, took in results:
            assert res.returncode == 0 and "FAIL" not in res.stdout, res.stdout
            assert took < 15, f"a check took {took:.1f} s with six running at once (want < 15 s)"
    finally:
        for name in names:
            subprocess.run(["docker", "rm", "-f", "-v", name], capture_output=True, timeout=120)
