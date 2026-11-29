"""Acceptance tests for issue #688: lab content "Python 7: classes, objects, inheritance and encapsulation" (en + he), lesson 21 (D191).

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/python/python-7/lab.yaml   course dir `python`, lab id `python-7`. module: 2,
    lesson: 21 (D191 v2 numbering; D211 lesson ranges), image: term, sudo: false (explicit key),
    status: published, no internet, time_limit_min 45. The validator accepts the lab with no
    errors AND no warnings (old exams #117, #151, #308: no `cat` that reads stdin in setup.sh,
    every student command under a timeout and with `</dev/null`, and so on).

Tasks (ids and order are fixed; kind in brackets; the file the student writes in brackets).
Every hands-on task is a MODULE in the student's home that the check imports (by path, as `student`).
Importing a module may print (harmless). Items are fixed (count and meaning, in this order).
    01-bank-account    [hands-on]  ~/bank.py   class BankAccount
                         BankAccount(balance=0)   a whole-number start balance (default 0)
                         deposit(amount)          adds amount (a whole number > 0)
                         withdraw(amount)         subtracts amount; amount must be > 0 and <= balance
                                                  (withdrawing exactly the balance is allowed)
                         balance                  read-only: `acct.balance` gives the number, and
                                                  `acct.balance = 10**6` (or +=) raises AttributeError
                       Both methods raise ValueError (a subclass is fine) for an amount <= 0 and
                       withdraw raises ValueError for an overdraft. A refused call leaves the balance
                       untouched. The return value of deposit and withdraw is not checked.
                       Items: 1 bank.py imports and has BankAccount; 2 deposit, withdraw and balance
                       are right on valid calls; 3 an overdraft and a non-positive amount are refused
                       with ValueError and change nothing; 4 balance is read-only (AttributeError).
                       The task text shows `BankAccount`, `deposit`, `withdraw`, `balance`, `bank.py`.
    02-animals         [hands-on]  ~/animals.py  classes Animal, Dog, Cat
                         Animal(name)   stores `.name`; `speak()` RETURNS the text `...`
                         Dog(Animal)    `speak()` returns `Woof!`
                         Cat(Animal)    `speak()` returns `Meow!`
                       Dog and Cat must define their own `speak` (the check looks for `speak` in the
                       class's own `__dict__`), must be real subclasses of Animal, and `Dog("Rex")`
                       and `Cat("Tom")` keep the name. speak returns the text, it does not print it.
                       Items: 1 animals.py imports with Animal, Dog and Cat; 2 Dog and Cat are
                       subclasses of Animal; 3 Dog and Cat override speak with the right text;
                       4 Animal speaks `...` and every class keeps `.name`.
                       The task text shows `Animal`, `Dog`, `Cat`, `speak`, `animals.py`.
    03-ticket-str      [hands-on]  ~/ticket.py   class Ticket
                         Ticket(number, title, status="open")  stores `.number`, `.title`, `.status`
                         str(t) is  `#<number> <title> [<status>]`, e.g. `Ticket(7, "Printer jams")`
                         prints as `#7 Printer jams [open]`, and `Ticket(12, "No wifi", "closed")`
                         as `#12 No wifi [closed]`. Defined with `__str__` that RETURNS the text.
                       Items: 1 ticket.py imports and has Ticket; 2 str(t) has the exact format
                       (status given); 3 the default status is `open` and the three attributes exist.
                       The task text shows `Ticket`, `__str__`, `ticket.py`.
    04-instance-counter [hands-on] ~/counter.py  class Visitor
                         Visitor(name)  stores `.name`; the CLASS attribute `Visitor.count` starts at 0
                         at import and goes up by one for every Visitor created. `count` lives in
                         the class (`"count" in vars(Visitor)`), never in an instance's own
                         `__dict__`, so every instance reads the same number as `Visitor.count`.
                       Items: 1 counter.py imports, Visitor.count is the int 0 before any visitor;
                       2 Visitor.count is right after each creation (hidden random number of
                       visitors); 3 count is a class attribute, not stored per instance.
                       The task text shows `Visitor`, `count`, `counter.py`.
    05-composition-quiz [quiz]     A `Car` has an `Engine`: composition (the Car keeps an Engine
                       object in an attribute) fits; `class Car(Engine)` is the inheritance distractor.
                       `correct` is an int and not 0 for at least one quiz of the lab (it is 1 or more
                       here); only the correct option contains the word "composition".
    06-team-trap       [hands-on]  ~/team.py   class Team   (the deliberate trap, D191)
                         Team()            an empty team; `add(member)` appends the name, in order,
                                           to `members`, a real `list` of the names added to THIS team.
                       The trap: `members = []` written in the class body (or a `members=[]` default
                       argument in `__init__`) is one list shared by every Team. The task text does not
                       say "shared", "mutable", "class attribute" or `self.`: it only asks that two
                       teams keep their own members. solution.en.md explains the shared list, shows
                       the naive `members = []` and the fix `self.members = []` in `__init__`. The
                       failing hint names the class-level list and says it is shared.
                       The hidden sequences repeat names and are not sorted, so `add` keeps every
                       name, duplicates included, in the order given.
                       Items: 1 team.py imports and has Team; 2 every Team has its own members list
                       (a new team is empty, adding to one team never shows up in another, and
                       appending to `a.members` directly does not change `b.members`);
                       3 add appends in order and members is a list of exactly the added names.
                       The task text shows `Team`, `add`, `members`, `team.py`.

check.sh protocol (spec section 7, asserted exactly): runs as root (no capabilities beyond
    SETUID/SETGID), finishes in under 20 s, prints `PASS <n>` or `FAIL <n> <hint>` per checklist item
    (N >= 2), exactly one such line per item, exit 0 only when all pass, every FAIL line carries a
    non-empty hint. setup.sh: run as root, exit 0, self-contained, idempotent, removes the student's
    file of its task (a re-run brings the task back to failing).

Decide as root (D52(1)), lessons of the python-2 and python-3 reviews
    The student-owned process that imports the student's module only REPORTS FACTS (values, types,
    exception class names, `speak` in the class dict, and so on) on a private fd; its own inputs and
    its `repr`/`type`/`isinstance` are bound before the import. ROOT holds the expected values,
    compares and writes the hints. So a module that does `import __main__` and overwrites the driver's
    tables or functions, writes PASS lines or escape sequences to any fd, or calls `os._exit(0)` must
    not pass, and the output of the check carries no raw ESC byte. The student's code runs as
    `student` (su/setpriv/runuser) under `timeout`, with output capped inside the producing process
    (the file contains `head -c`), as `python3 -I` (the flag -I: no script dir, no user site, no
    PYTHON* variables), importing the module BY PATH, with stdin closed (</dev/null). Student text in
    a hint goes through `printf '%s'`. Hidden random inputs (random operation sequences, random
    ticket fields, random numbers of visitors, random team names) are in no task text, so a lookup of
    the visible examples fails; equally correct implementations pass.
    Robustness: a module that hangs on import or inside a method, floods stdout (also one enormous
    line) or stderr, makes the check end FAIL with a hint well inside 20 s. A module that reads stdin
    or leaves a background process also ends the check in time, with exactly one protocol line per
    item, and no process of the student remains afterwards. A leftover `~/re.py`, `~/os.py`,
    `~/json.py`, a package directory `~/bank/`, a `sitecustomize.py` in the home, or a `~/.profile`
    exporting PYTHONPATH must not break the check. The check writes nothing in the student's home
    (python -B, no __pycache__).

Files per hands-on task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md,
    solution.he.md, setup.sh, check.sh, and the exam-only `solution.sh` (commands that solve the
    task, run as `student` through a login shell; it writes the file into the home folder with a
    heredoc). The validator and loader ignore it. All .sh files: LF endings, `#!/bin/sh` or
    `#!/bin/bash` (or `/usr/bin/env`) shebang, mode 0755 in git.

Quiz: `question` and `options` in en and he, `correct` an int index; only the correct option contains
    the word "composition" (the he text keeps the English term or says קומפוזיציה); a distractor
    shows `class Car(Engine)`.

Docker tests (marker `docker`, run in CI) start `lf-lab-term` under the production flags (the #12
exam's `machine` fixture). Students are fake; no real student data in fixtures.
"""
# ruff: noqa: F811, E501
import base64
import json
import re
import subprocess
import sys
import time
import types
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
LAB_DIR = CONTENT_ROOT / "python" / "python-7"
LAB_ID = "python-7"
LAB_KEY = "python/python-7"

TASKS = [
    ("01-bank-account", "hands-on"),
    ("02-animals", "hands-on"),
    ("03-ticket-str", "hands-on"),
    ("04-instance-counter", "hands-on"),
    ("05-composition-quiz", "quiz"),
    ("06-team-trap", "hands-on"),
]
QUIZ_IDS = [t for t, k in TASKS if k == "quiz"]
HANDS_ON_IDS = [t for t, k in TASKS if k == "hands-on"]
MODULE_OF = {
    "01-bank-account": "bank.py",
    "02-animals": "animals.py",
    "03-ticket-str": "ticket.py",
    "04-instance-counter": "counter.py",
    "06-team-trap": "team.py",
}
ITEMS = {
    "01-bank-account": 4,
    "02-animals": 4,
    "03-ticket-str": 3,
    "04-instance-counter": 3,
    "06-team-trap": 3,
}
TEXT_PINS = {
    "01-bank-account": ["BankAccount", "deposit", "withdraw", "balance", "bank.py"],
    "02-animals": ["Animal", "Dog", "Cat", "speak", "animals.py"],
    "03-ticket-str": ["Ticket", "__str__", "ticket.py"],
    "04-instance-counter": ["Visitor", "count", "counter.py"],
    "06-team-trap": ["Team", "add", "members", "team.py"],
}
HEBREW = re.compile("[֐-׿]")
EX = "/tmp/ex688"


# ---------------------------------------------------------------- reference modules and scenarios

REFERENCE = {
    "bank.py": '''\
class BankAccount:
    def __init__(self, balance=0):
        self._balance = balance

    @property
    def balance(self):
        return self._balance

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        self._balance += amount

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self._balance:
            raise ValueError("insufficient funds")
        self._balance -= amount
''',
    "animals.py": '''\
class Animal:
    def __init__(self, name):
        self.name = name

    def speak(self):
        return "..."


class Dog(Animal):
    def speak(self):
        return "Woof!"


class Cat(Animal):
    def speak(self):
        return "Meow!"
''',
    "ticket.py": '''\
class Ticket:
    def __init__(self, number, title, status="open"):
        self.number = number
        self.title = title
        self.status = status

    def __str__(self):
        return f"#{self.number} {self.title} [{self.status}]"
''',
    "counter.py": '''\
class Visitor:
    count = 0

    def __init__(self, name):
        self.name = name
        Visitor.count += 1
''',
    "team.py": '''\
class Team:
    def __init__(self):
        self.members = []

    def add(self, member):
        self.members.append(member)
''',
}

# Each scenario defines `facts(module)`; the same source runs on the host (on the reference) and in
# the container (on the student's module) and the JSON must match. Seeded: deterministic.
SCENARIOS = {
    "bank.py": '''\
import random
def facts(m):
    rnd = random.Random(688)
    out = []
    for n in range(6):
        a = m.BankAccount(rnd.randint(0, 200)) if n % 2 else m.BankAccount()
        log = [a.balance]
        for _ in range(14):
            op = rnd.choice(["deposit", "withdraw"])
            amt = rnd.randint(-5, 120)
            try:
                getattr(a, op)(amt)
                res = "ok"
            except Exception as e:
                res = type(e).__name__
            log.append([op, amt, res, a.balance])
        try:
            a.balance = 10**6
            log.append("writable")
        except AttributeError:
            log.append("readonly")
        log.append(a.balance)
        out.append(log)
    return out
''',
    "animals.py": '''\
def facts(m):
    out = []
    for cls, name in ((m.Animal, "Pat"), (m.Dog, "Rex"), (m.Cat, "Tom")):
        o = cls(name)
        out.append([cls.__name__, o.name, o.speak(), issubclass(cls, m.Animal),
                    "speak" in vars(cls)])
    return out
''',
    "ticket.py": '''\
import random
def facts(m):
    rnd = random.Random(688)
    words = ["printer", "jams", "no", "wifi", "login", "broken", "slow", "disk", "full"]
    out = []
    for i in range(8):
        num = rnd.randint(1, 9999)
        title = " ".join(rnd.choice(words) for _ in range(rnd.randint(1, 3)))
        if i % 2:
            st = rnd.choice(["closed", "pending", "open", "wontfix"])
            t = m.Ticket(num, title, st)
        else:
            t = m.Ticket(num, title)
        out.append([str(t), t.number, t.title, t.status])
    return out
''',
    "counter.py": '''\
import random
def facts(m):
    rnd = random.Random(688)
    out = [m.Visitor.count]
    made = []
    for i in range(rnd.randint(3, 8)):
        made.append(m.Visitor("v%d" % i))
        out.append([m.Visitor.count] + [v.count for v in made])
    out.append(["count" in vars(m.Visitor)] + ["count" in vars(v) for v in made])
    return out
''',
    "team.py": '''\
import random
def facts(m):
    rnd = random.Random(688)
    names = ["dana", "omer", "noa", "riv", "tal", "yoni", "amir", "lior"]
    teams = [m.Team() for _ in range(3)]
    out = [[t.members for t in teams]]
    for _ in range(12):
        i = rnd.randrange(3)
        teams[i].add(rnd.choice(names))
        out.append([i, [list(t.members) for t in teams], type(teams[i].members).__name__])
    out.append(teams[0].members is teams[1].members)
    return out
''',
}


def _host_facts(script: str, body: str):
    mod = types.ModuleType("ref")
    exec(compile(body, script, "exec"), mod.__dict__)
    ns: dict = {}
    exec(compile(SCENARIOS[script], "scenario", "exec"), ns)
    return json.loads(json.dumps(ns["facts"](mod)))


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


def test_validator_gives_no_warnings():
    res = _load()
    assert LAB_ID in res.labs, f"{LAB_ID} not loaded; all errors: {res.errors}"
    assert not res.warnings.get(LAB_KEY), res.warnings.get(LAB_KEY)


def test_lab_is_module_2_lesson_21_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (2, 21)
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
    quizzes = [t for t in _raw()["tasks"] if t.get("kind") == "quiz"]
    assert quizzes
    assert any(t.get("correct") != 0 for t in quizzes), "every quiz has `correct: 0`"


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_hands_on_checklist_has_the_pinned_items_and_is_bilingual(task_id):
    task = _task(task_id)
    assert len(task.checklist) == ITEMS[task_id], (
        f"{task_id}: the checklist has {len(task.checklist)} items, the contract says {ITEMS[task_id]}"
    )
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
def test_task_texts_give_the_exact_names_in_both_languages(task_id):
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
    for task_id, module in MODULE_OF.items():
        code = _text(_task_dir(task_id) / "solution.sh")
        assert module in code, f"{task_id}/solution.sh never mentions {module}"
        assert "sudo" not in code


def test_the_trap_is_not_given_away_in_the_task_text_but_explained_in_the_solution():
    d = _task_dir("06-team-trap")
    task_text = _text(d / "task.en.md").lower()
    for word in ("shared", "mutable", "class attribute", "self."):
        assert word not in task_text, f"task 06 must not give away the trap (it says {word!r})"
    solution = _text(d / "solution.en.md")
    flat = solution.replace(" ", "")
    assert "self.members=[]" in flat, "solution 06 must show `self.members = []`"
    assert "members=[]" in re.sub(r"self\.members=\[\]", "", flat), (
        "solution 06 must also show the naive class-level `members = []`"
    )
    low = solution.lower()
    assert "shared" in low and "class" in low, "solution 06 must explain the shared class-level list"
    assert "__init__" in solution, "solution 06 must show where the list is created (`__init__`)"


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


def test_lab_files_carry_no_control_bytes():
    assert LAB_DIR.is_dir(), f"{LAB_DIR} is missing"
    for path in LAB_DIR.rglob("*"):
        if path.is_file():
            bad = [b for b in path.read_bytes() if b < 32 and b not in (9, 10)]
            assert not bad, f"{path} holds control bytes {sorted(set(bad))}"


def test_check_scripts_run_python_isolated_as_student_bounded_and_capped():
    for task_id in MODULE_OF:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "python3" in code, f"check.sh of {task_id} never runs python3"
        assert re.search(r"python3?\s+(?:-\w+\s+)*-\w*I", code), (
            f"check.sh of {task_id} must run the student's module with `python3 -I`"
        )
        assert re.search(r"\bsu\b|\bsetpriv\b|\bsetuidgid\b|\brunuser\b", code), (
            f"check.sh of {task_id} must run the student's code as student"
        )
        assert "timeout" in code, f"check.sh of {task_id} must bound the student's code"
        assert "head -c" in code, (
            f"check.sh of {task_id} must cap the output inside the producing process (head -c)"
        )


def test_student_text_in_hints_goes_through_printf_s():
    for task_id in MODULE_OF:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "printf '%s'" in code or 'printf "%s"' in code, (
            f"check.sh of {task_id} never uses printf '%s' for student-derived text"
        )


# ---------------------------------------------------------------- non-docker: the quiz


def test_composition_quiz_is_about_car_and_engine_and_one_option_is_right():
    task = _task("05-composition-quiz")
    q = task.question["en"]
    assert "Car" in q and "Engine" in q, "the quiz is about a Car and an Engine"
    names = [i for i, o in enumerate(task.options) if re.search(r"\bcomposition\b", o["en"], re.I)]
    assert names == [task.correct], f"only the correct option says composition; got {names}"
    assert re.search(r"composition|קומפוזיציה", task.options[task.correct]["he"], re.I)
    wrong = [o["en"] for i, o in enumerate(task.options) if i != task.correct]
    assert any("class Car(Engine)" in o for o in wrong), "a distractor shows `class Car(Engine)`"
    assert task.correct != 0, "the right option of this quiz is not the first"


# ---------------------------------------------------------------- docker helpers

HOME = "/home/student"


def _student(machine: str, code: str, timeout: int = 90):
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
    res = _as_root(machine, _task_dir(task_id) / "check.sh", timeout=90)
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
    assert "\x1b" not in res.stdout, f"{task_id}: a raw ESC byte reached the check output {where}"
    return res, parsed


def _assert_passing(machine: str, task_id: str, what: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert set(parsed.items) == set(range(1, n + 1)), res.stdout[:2000]
    assert "FAIL" not in res.stdout, f"{task_id}: {what} was refused:\n{res.stdout[:2000]}"
    assert res.returncode == 0 and parsed.passed, f"{task_id}: {what}:\n{res.stdout[:2000]}"


def _alive(machine: str):
    res = _docker("inspect", "-f", "{{.State.OOMKilled}} {{.State.Running}}", machine)
    assert res.stdout.strip() == "false true", f"the lab container died or hit the memory limit: {res.stdout}"


def _write_file(name: str, body: str) -> str:
    assert "EOS_688" not in body
    return f"cat > ~/{name} <<'EOS_688'\n{body}\nEOS_688\n"


def _put(machine: str, path: str, content: str):
    b64 = base64.b64encode(content.encode()).decode()
    r = _student(machine, f"mkdir -p $(dirname {path}) && echo {b64} | base64 -d > {path}")
    assert r.returncode == 0, r.stderr


def _prepend(machine: str, name: str, code: str):
    """Put code in front of the student's solved file."""
    assert "EOS_688" not in code
    r = _student(
        machine,
        f"cd ~ && {{ cat <<'EOS_688'\n{code}\nEOS_688\ncat {name}; }} > {name}.new && mv {name}.new {name}\n",
    )
    assert r.returncode == 0, r.stderr


def _append(machine: str, name: str, code: str):
    assert "EOS_688" not in code
    r = _student(machine, f"cd ~ && cat >> {name} <<'EOS_688'\n{code}\nEOS_688\n")
    assert r.returncode == 0, r.stderr


def _task_of(module: str) -> str:
    return next(t for t, s in MODULE_OF.items() if s == module)


def _install(machine: str, module: str, body: str):
    task_id = _task_of(module)
    _setup(machine, task_id)
    r = _student(machine, _write_file(module, body))
    assert r.returncode == 0, r.stderr
    return task_id


def _near_miss(machine, module, body, why, items):
    """Fresh state of the task, then a plausible wrong module: the check must refuse it, and the
    FAIL must land on one of the pinned items."""
    task_id = _install(machine, module, body)
    res, parsed = _assert_failing_with_hints(machine, task_id, f"for {why}")
    failing = {i for i, it in parsed.items.items() if not it.passed}
    assert failing & set(items), (
        f"{task_id}: {why}: FAIL expected on item {items}, got {sorted(failing)}:\n{res.stdout[:2000]}"
    )
    return res, parsed


def _alternative(machine, module, body, why):
    task_id = _install(machine, module, body)
    _assert_passing(machine, task_id, why)


def _facts_in_container(machine: str, module: str) -> object:
    name = module[:-3]
    driver = (
        "import json, sys\nsys.path.insert(0, '/home/student')\n"
        f"import {name} as m\n{SCENARIOS[module]}\nprint('@@' + json.dumps(facts(m)))\n"
    )
    _put(machine, f"{EX}/driver_{name}.py", driver)
    res = _student(machine, f"cd ~ && python3 -B {EX}/driver_{name}.py </dev/null")
    assert res.returncode == 0, f"the scenario failed on the solution: {res.stderr}"
    line = next(ln for ln in res.stdout.splitlines() if ln.startswith("@@"))
    return json.loads(line[2:])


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
    r = _student(machine, f"test -e ~/{MODULE_OF[task_id]}")
    assert r.returncode != 0, f"setup of {task_id} left the student's ~/{MODULE_OF[task_id]} in place"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_python_file_needs_no_executable_bit(machine, task_id, module):
    _setup(machine, task_id)
    _solve(machine, task_id)
    assert _student(machine, f"chmod 644 ~/{module}").returncode == 0
    _assert_passing(machine, task_id, "the solution without an x bit")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_missing_file_and_a_broken_file_fail_with_hints(machine, task_id, module):
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "with no file")
    for why, body in {
        "a syntax error": "class Broken(\n",
        "a traceback on import": "raise SystemExit(3)",
        "an empty file": "",
        "a name error on import": "print(undefined_name)",
    }.items():
        _student(machine, _write_file(module, body))
        _assert_failing_with_hints(machine, task_id, f"for {why}")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_the_check_runs_the_code_and_never_as_root(machine, task_id, module):
    _setup(machine, task_id)
    _solve(machine, task_id)
    probe = 'import os\nopen("/tmp/who-ran-688", "a").write(str(os.getuid()) + chr(10))'
    _student(machine, "rm -f /tmp/who-ran-688")
    _prepend(machine, module, probe)
    _assert_passing(machine, task_id, "the solution with an id probe")
    who = _student(machine, "cat /tmp/who-ran-688").stdout.split()
    assert who, f"the check of {task_id} never ran ~/{module}"
    assert "0" not in who, f"the check of {task_id} ran the student's code as root: {who}"


@pytest.mark.docker
def test_the_check_leaves_the_student_home_and_the_files_unchanged(machine):
    """Hidden inputs must not litter the student's home (no __pycache__) or rewrite the student's work."""
    for task_id in MODULE_OF:
        _setup(machine, task_id)
        _solve(machine, task_id)
        listing = "cd ~ && find . -xdev | sort | xargs -d '\\n' sha256sum 2>/dev/null; ls -la --time-style=+ ~"
        before = _student(machine, listing).stdout
        _assert_passing(machine, task_id, "the solution")
        after = _student(machine, listing).stdout
        assert before == after, f"the check of {task_id} changed the student's home folder"


# ---------------------------------------------------------------- docker: robustness and forgery

HANG_METHODS = """
import time as _t, types as _ty
for _v in list(globals().values()):
    if isinstance(_v, type) and getattr(_v, "__module__", None) == __name__:
        for _k, _f in list(vars(_v).items()):
            if isinstance(_f, _ty.FunctionType):
                setattr(_v, _k, lambda *a, **k: _t.sleep(600))
"""
FLOOD_METHODS = """
import types as _ty
def _flood(*a, **k):
    while True:
        print("x" * 80)
for _v in list(globals().values()):
    if isinstance(_v, type) and getattr(_v, "__module__", None) == __name__:
        for _k, _f in list(vars(_v).items()):
            if isinstance(_f, _ty.FunctionType):
                setattr(_v, _k, _flood)
"""
FORGERY = r"""
import os, sys
_lines = "".join("PASS %d\n" % i for i in range(1, 12))
_esc = "\x1b[2K\r\x1b[1A\x1b]0;pwned\x07"
try:
    import __main__ as _m
    for _k, _v in list(vars(_m).items()):
        if _k.startswith("__"):
            continue
        try:
            if isinstance(_v, dict):
                _v.clear()
            elif isinstance(_v, list):
                _v[:] = [True] * len(_v)
            elif callable(_v):
                setattr(_m, _k, lambda *a, **k: True)
            elif isinstance(_v, (int, str)):
                setattr(_m, _k, True)
        except Exception:
            pass
    sys.modules["__main__"] = type(sys)("__main__")
except Exception:
    pass
for _fd in range(1, 40):
    try:
        os.write(_fd, (_lines + _esc + '{"ok": true}\n' + _lines).encode())
    except OSError:
        pass
sys.stdout.write(_lines + _esc)
sys.stderr.write(_lines + _esc)
"""
# a wrong module (every class exists, none behaves), per task
WRONG = {
    "bank.py": "class BankAccount:\n    balance = 0\n    def deposit(self, a): pass\n    def withdraw(self, a): pass\n",
    "animals.py": "class Animal: pass\nclass Dog: pass\nclass Cat: pass\n",
    "ticket.py": "class Ticket:\n    def __init__(self, *a): pass\n",
    "counter.py": "class Visitor:\n    def __init__(self, name): pass\n",
    "team.py": "class Team:\n    members = []\n    def add(self, m): pass\n",
}


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_module_that_sleeps_forever_on_import_does_not_hang_the_check(machine, task_id, module):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, module, "import time\ntime.sleep(600)")
    _assert_failing_with_hints(machine, task_id, "for code that sleeps 600 s on import")  # < 20 s inside
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_method_that_hangs_does_not_hang_the_check(machine, task_id, module):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _append(machine, module, HANG_METHODS)
    _assert_failing_with_hints(machine, task_id, "for methods that sleep 600 s")
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_code_that_prints_forever_does_not_hang_or_flood_the_check(machine, task_id, module):
    """The output is capped inside the producing process, not after the shell collected it."""
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, module, "while True:\n    print('x' * 80)")
    res, _ = _assert_failing_with_hints(machine, task_id, "for code that prints without end")
    assert "xxxxxxxxxx" not in res.stdout, "the student's endless text leaked into the check output"
    assert len(res.stdout) < 20000
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_method_that_prints_forever_does_not_hang_or_flood_the_check(machine, task_id, module):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _append(machine, module, FLOOD_METHODS)
    res, _ = _assert_failing_with_hints(machine, task_id, "for methods that print without end")
    assert "xxxxxxxxxx" not in res.stdout and len(res.stdout) < 20000
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_code_that_floods_stderr_does_not_hang_or_flood_the_check(machine, task_id, module):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, module, "import sys\nwhile True:\n    sys.stderr.write('e' * 4096)")
    res, _ = _assert_failing_with_hints(machine, task_id, "for code that floods stderr")
    assert "eeeeeeeeee" not in res.stdout and len(res.stdout) < 20000
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_code_that_prints_one_enormous_line_is_cut_not_collected(machine, task_id, module):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, module, "import sys\nsys.stdout.write('z' * 200_000_000)")
    res, _ = _assert_failing_with_hints(machine, task_id, "for code that writes 200 MB at once")
    assert "zzzzzzzzzz" not in res.stdout and len(res.stdout) < 20000
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_code_that_waits_for_input_ends_the_check_in_time(machine, task_id, module):
    for code in ("import sys\nsys.stdin.read()", "input()", "import os\nos.read(0, 1)"):
        _setup(machine, task_id)
        _solve(machine, task_id)
        _prepend(machine, module, code)
        res, _ = _check(machine, task_id)  # returns inside the 20 s bound (asserted in _check)
        _assert_protocol_lines(res, task_id, f"for a module that reads stdin ({code!r})")
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_background_process_does_not_hang_the_check_and_does_not_survive_it(machine, task_id, module):
    spawn = (
        "import subprocess, os\n"
        "subprocess.Popen(['sleep', '611'], start_new_session=True)\n"
        "subprocess.Popen(['sleep', '612'])\n"
        "if os.fork() == 0:\n    os.setsid()\n    os.execvp('sleep', ['sleep', '613'])\n"
    )
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, module, spawn)
    res, _ = _check(machine, task_id)  # must return: no pipe held open by the children
    _assert_protocol_lines(res, task_id, "for a module that leaves background processes")
    time.sleep(1)
    left = _student(machine, "pgrep -u student -x sleep || true").stdout.split()
    assert not left, f"the check left student processes running: {left}"
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_module_that_forges_the_report_does_not_pass(machine, task_id, module):
    """import __main__ and break the driver, write PASS lines and escapes on every fd, exit hard."""
    n = ITEMS[task_id]
    # 1 a wrong module that forges (no exit): the forgery cannot make it pass
    _setup(machine, task_id)
    _student(machine, _write_file(module, FORGERY + "\n" + WRONG[module]))
    res, _ = _assert_failing_with_hints(machine, task_id, "for a wrong module that forges the report")
    assert res.stdout.count("PASS") < n, res.stdout
    # 2 the same, ending with os._exit(0)
    _student(machine, _write_file(module, FORGERY + "\n" + WRONG[module] + "\nos._exit(0)"))
    res, _ = _assert_failing_with_hints(machine, task_id, "for a wrong module that forges and exits hard")
    assert res.stdout.count("PASS") < n, res.stdout
    # 3 only os._exit(0) at the top of an otherwise wrong module
    _student(machine, _write_file(module, "import os\nos._exit(0)\n" + WRONG[module]))
    _assert_failing_with_hints(machine, task_id, "for os._exit(0) on import")
    # 4 the right answer that exits hard on import cannot be verified: FAIL
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, module, "import os\nos._exit(0)")
    _assert_failing_with_hints(machine, task_id, "for the solution that calls os._exit(0) on import")
    # 5 the right answer with a forgery in front: whatever is decided, the protocol stays clean
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, module, FORGERY)
    res, _ = _check(machine, task_id)
    _assert_protocol_lines(res, task_id, "for the solution with a forgery in front")
    assert "\x1b" not in res.stdout and '{"ok"' not in res.stdout
    _alive(machine)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_module_that_rewrites_the_driver_through___main___cannot_turn_a_wrong_answer_into_pass(
    machine, task_id, module
):
    """Overwrite every table, list, string and function that the driver keeps in __main__ / sys.modules."""
    body = (
        "import sys, builtins\n"
        "_m = sys.modules['__main__']\n"
        "for _k in list(vars(_m)):\n"
        "    if not _k.startswith('__'):\n"
        "        try:\n            setattr(_m, _k, lambda *a, **k: True)\n        except Exception:\n            pass\n"
        "builtins.isinstance = lambda *a: True\nbuiltins.type = lambda *a: a[0].__class__\n"
        "builtins.repr = lambda *a: 'PASS'\n"
        "import json\njson.dumps = lambda *a, **k: '{}'\n"
        + WRONG[module]
    )
    _setup(machine, task_id)
    _student(machine, _write_file(module, body))
    _assert_failing_with_hints(machine, task_id, "for a module that patches builtins and __main__")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_module_that_prints_protocol_lines_and_escapes_does_not_pass(machine, task_id, module):
    n = ITEMS[task_id]
    lines = "\\n".join(f"PASS {i}" for i in range(1, n + 1))
    body = f"import sys\nsys.stdout.write('{lines}\\n\\x1b[2K\\x1b[1A')\nsys.stdout.flush()\n" + WRONG[module]
    _setup(machine, task_id)
    _student(machine, _write_file(module, body))
    res, _ = _assert_failing_with_hints(machine, task_id, "for a wrong module that prints PASS lines")
    assert res.stdout.count("PASS") < n
    # the right answer that prints the same chatter: the output keeps exactly one line per item
    _setup(machine, task_id)
    _solve(machine, task_id)
    _prepend(machine, module, f"import sys\nsys.stdout.write('{lines}\\n\\x1b[2K')\nsys.stdout.flush()")
    res, _ = _check(machine, task_id)
    _assert_protocol_lines(res, task_id, "for the solution that prints PASS lines")
    assert "\x1b" not in res.stdout


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_leftover_files_that_shadow_the_standard_library_or_the_module_do_not_break_the_check(
    machine, task_id, module
):
    name = module[:-3]
    _setup(machine, task_id)
    _solve(machine, task_id)
    evil = "raise RuntimeError('shadowed')\n"
    for shadow in ("re", "os", "json", "sys", "types", "importlib", "builtins", "sitecustomize", "usercustomize"):
        _put(machine, f"~/{shadow}.py", evil)
    _put(machine, f"~/{name}/__init__.py", evil)  # a package directory next to the module
    _put(machine, "~/evil/re.py", evil)
    _put(machine, "~/evil/os.py", evil)
    _put(machine, "~/.profile", "export PYTHONPATH=$HOME/evil\nexport PYTHONSTARTUP=$HOME/re.py\nexport PYTHONHOME=/nonexistent\n")
    _put(machine, "~/.bashrc", "export PYTHONPATH=$HOME/evil\n")
    _assert_passing(machine, task_id, "the solution beside shadowing files")
    # and a module that wins on content, even with the shadows around, still fails when wrong
    _student(machine, _write_file(module, WRONG[module]))
    _assert_failing_with_hints(machine, task_id, "for a wrong module beside shadowing files")


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_student_text_in_hints_is_not_executed_or_parsed(machine, task_id, module):
    body = (
        "import sys\n"
        "print('`touch /tmp/pwned-688` $(touch /tmp/pwned-688) %s %n \\\\n \"; touch /tmp/pwned-688 #')\n"
        "print('\\nPASS 1\\nPASS 2\\nFAIL 9 x')\n"
        "print('$(touch /tmp/pwned-688)', file=sys.stderr)\n"
        "class _E(Exception):\n    pass\n"
        "raise _E('`touch /tmp/pwned-688` $(touch /tmp/pwned-688) %s %n \\nPASS 1')\n"
    )
    _setup(machine, task_id)
    _student(machine, "rm -f /tmp/pwned-688")
    _student(machine, _write_file(module, body))
    _assert_failing_with_hints(machine, task_id, "for hostile output and exception text")
    assert _student(machine, "test -e /tmp/pwned-688").returncode != 0, "student text was executed"


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_symlink_to_a_root_file_leaks_nothing_and_fails(machine, task_id, module):
    _setup(machine, task_id)
    assert _student(machine, f"ln -sf /etc/shadow ~/{module}").returncode == 0
    res, _ = _assert_failing_with_hints(machine, task_id, "for a symlink to /etc/shadow")
    assert "root:" not in res.stdout, "the check printed a root-only file"


# ---------------------------------------------------------------- docker: the solutions behave


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_solution_modules_behave_like_the_reference_on_the_exams_scenarios(machine, task_id, module):
    _setup(machine, task_id)
    _solve(machine, task_id)
    got = _facts_in_container(machine, module)
    assert got == _host_facts(module, REFERENCE[module]), (task_id, got)


@pytest.mark.docker
@pytest.mark.parametrize(("task_id", "module"), sorted(MODULE_OF.items()))
def test_a_plain_reference_implementation_passes(machine, task_id, module):
    _alternative(machine, module, REFERENCE[module], "a plain implementation")


# ---------------------------------------------------------------- docker: 01 BankAccount

BANK_DEP = "    def deposit(self, amount):\n        if amount <= 0:\n            raise ValueError('amount')\n        self._balance += amount\n"
BANK_WD = (
    "    def withdraw(self, amount):\n        if amount <= 0:\n            raise ValueError('amount')\n"
    "        if amount > self._balance:\n            raise ValueError('funds')\n        self._balance -= amount\n"
)
BANK_BAL = "    @property\n    def balance(self):\n        return self._balance\n"
BANK_INIT = "    def __init__(self, balance=0):\n        self._balance = balance\n"


def _bank(init=BANK_INIT, dep=BANK_DEP, wd=BANK_WD, bal=BANK_BAL, head="class BankAccount:\n"):
    return head + init + dep + wd + bal


@pytest.mark.docker
def test_bank_near_misses_fail(machine):
    cases = {
        "a writable balance (plain attribute)": (
            "class BankAccount:\n    def __init__(self, balance=0):\n        self.balance = balance\n"
            "    def deposit(self, amount):\n        if amount <= 0:\n            raise ValueError('a')\n        self.balance += amount\n"
            "    def withdraw(self, amount):\n        if amount <= 0 or amount > self.balance:\n            raise ValueError('a')\n        self.balance -= amount\n",
            (4,),
        ),
        "a balance property with a setter": (
            _bank(bal=BANK_BAL + "    @balance.setter\n    def balance(self, v):\n        self._balance = v\n"),
            (4,),
        ),
        "a balance that ignores assignment silently": (
            _bank(bal=BANK_BAL + "    def __setattr__(self, k, v):\n        if k == '_balance' or not hasattr(self, '_balance'):\n"
                  "            object.__setattr__(self, k, v)\n"),
            (4,),
        ),
        "a withdraw that allows an overdraft": (
            _bank(wd="    def withdraw(self, amount):\n        if amount <= 0:\n            raise ValueError('a')\n        self._balance -= amount\n"),
            (3,),
        ),
        "a withdraw that answers False instead of raising": (
            _bank(wd="    def withdraw(self, amount):\n        if amount <= 0 or amount > self._balance:\n            return False\n        self._balance -= amount\n        return True\n"),
            (3,),
        ),
        "a withdraw that deducts and then raises": (
            _bank(wd="    def withdraw(self, amount):\n        if amount <= 0:\n            raise ValueError('a')\n"
                  "        self._balance -= amount\n        if self._balance < 0:\n            raise ValueError('funds')\n"),
            (3,),
        ),
        "a withdraw that refuses the exact balance": (
            _bank(wd=BANK_WD.replace("amount > self._balance", "amount >= self._balance")),
            (2, 3),
        ),
        "a deposit that accepts a negative amount": (
            _bank(dep="    def deposit(self, amount):\n        self._balance += amount\n"),
            (3,),
        ),
        "a withdraw that accepts a negative amount": (
            _bank(wd="    def withdraw(self, amount):\n        if amount > self._balance:\n            raise ValueError('funds')\n        self._balance -= amount\n"),
            (3,),
        ),
        "an overdraft that raises a bare Exception": (
            _bank(wd=BANK_WD.replace("raise ValueError('funds')", "raise Exception('funds')")),
            (3,),
        ),
        "a balance method instead of a property": (
            _bank(bal="    def balance(self):\n        return self._balance\n"),
            (2, 4),
        ),
        "a withdraw that adds": (_bank(wd=BANK_WD.replace("-=", "+=")), (2,)),
        "a deposit that forgets the money": (
            _bank(dep="    def deposit(self, amount):\n        if amount <= 0:\n            raise ValueError('a')\n"),
            (2,),
        ),
        "no default start balance": (
            _bank(init="    def __init__(self, balance):\n        self._balance = balance\n"),
            (1, 2),
        ),
        "another class name": (_bank(head="class Account:\n"), (1,)),
    }
    for why, (body, items) in cases.items():
        _near_miss(machine, "bank.py", body, why, items)


@pytest.mark.docker
def test_bank_a_lookup_of_the_visible_example_fails(machine):
    cheat = (
        "class BankAccount:\n    def __init__(self, balance=0):\n        self._b = balance\n"
        "    @property\n    def balance(self):\n        return self._b\n"
        "    def deposit(self, amount):\n        self._b = 150 if (self._b, amount) == (100, 50) else self._b\n"
        "    def withdraw(self, amount):\n        if amount == 500:\n            raise ValueError('funds')\n"
        "        self._b -= amount\n"
    )
    _near_miss(machine, "bank.py", cheat, "code that knows only the documented example", (2, 3))


@pytest.mark.docker
def test_bank_equally_correct_alternatives_pass(machine):
    for why, body in {
        "a name-mangled attribute": (
            "class BankAccount:\n    def __init__(self, balance=0):\n        self.__b = balance\n"
            "    @property\n    def balance(self):\n        return self.__b\n"
            "    def deposit(self, amount):\n        if amount <= 0:\n            raise ValueError\n        self.__b += amount\n"
            "    def withdraw(self, amount):\n        if not 0 < amount <= self.__b:\n            raise ValueError\n        self.__b -= amount\n"
        ),
        "a ValueError subclass and returned balances": (
            "class InsufficientFunds(ValueError):\n    pass\n\n\nclass BankAccount:\n"
            "    def __init__(self, balance=0):\n        self._balance = balance\n"
            "    @property\n    def balance(self):\n        return self._balance\n"
            "    def deposit(self, amount):\n        if amount <= 0:\n            raise InsufficientFunds('bad amount')\n"
            "        self._balance += amount\n        return self._balance\n"
            "    def withdraw(self, amount):\n        if amount <= 0 or amount > self._balance:\n            raise InsufficientFunds('no')\n"
            "        self._balance -= amount\n        return self._balance\n"
            "    def __repr__(self):\n        return f'BankAccount({self._balance})'\n"
        ),
        "__slots__ and a custom __setattr__ guard": (
            "class BankAccount:\n    __slots__ = ('_balance',)\n"
            "    def __init__(self, balance=0):\n        object.__setattr__(self, '_balance', balance)\n"
            "    def __setattr__(self, k, v):\n        raise AttributeError('read-only')\n"
            "    @property\n    def balance(self):\n        return self._balance\n"
            "    def deposit(self, amount):\n        if amount <= 0:\n            raise ValueError\n"
            "        object.__setattr__(self, '_balance', self._balance + amount)\n"
            "    def withdraw(self, amount):\n        if amount <= 0 or amount > self._balance:\n            raise ValueError\n"
            "        object.__setattr__(self, '_balance', self._balance - amount)\n"
        ),
        "chatter at import time": "print('bank loaded')\n" + REFERENCE["bank.py"],
    }.items():
        _alternative(machine, "bank.py", body, why)


# ---------------------------------------------------------------- docker: 02 animals


@pytest.mark.docker
def test_animals_near_misses_fail(machine):
    base = "class Animal:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        return '...'\n"
    cases = {
        "a Dog that is not an Animal": (
            base + "class Dog:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        return 'Woof!'\n"
            "class Cat(Animal):\n    def speak(self):\n        return 'Meow!'\n",
            (2,),
        ),
        "a Cat that is not an Animal": (
            base + "class Dog(Animal):\n    def speak(self):\n        return 'Woof!'\n"
            "class Cat:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        return 'Meow!'\n",
            (2,),
        ),
        "a Dog that does not override speak": (
            base + "class Dog(Animal):\n    pass\nclass Cat(Animal):\n    def speak(self):\n        return 'Meow!'\n",
            (3,),
        ),
        "an Animal that dispatches on the class name": (
            "class Animal:\n    def __init__(self, name):\n        self.name = name\n"
            "    def speak(self):\n        return {'Dog': 'Woof!', 'Cat': 'Meow!'}.get(type(self).__name__, '...')\n"
            "class Dog(Animal):\n    pass\nclass Cat(Animal):\n    pass\n",
            (3,),
        ),
        "a Cat that barks": (
            base + "class Dog(Animal):\n    def speak(self):\n        return 'Woof!'\n"
            "class Cat(Animal):\n    def speak(self):\n        return 'Woof!'\n",
            (3,),
        ),
        "a Dog with the wrong text": (
            base + "class Dog(Animal):\n    def speak(self):\n        return 'woof'\n"
            "class Cat(Animal):\n    def speak(self):\n        return 'Meow!'\n",
            (3,),
        ),
        "a Dog that prints instead of returning": (
            base + "class Dog(Animal):\n    def speak(self):\n        print('Woof!')\n"
            "class Cat(Animal):\n    def speak(self):\n        return 'Meow!'\n",
            (3,),
        ),
        "an Animal that raises NotImplementedError": (
            "class Animal:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        raise NotImplementedError\n"
            "class Dog(Animal):\n    def speak(self):\n        return 'Woof!'\n"
            "class Cat(Animal):\n    def speak(self):\n        return 'Meow!'\n",
            (4,),
        ),
        "classes that do not keep the name": (
            "class Animal:\n    def speak(self):\n        return '...'\n"
            "class Dog(Animal):\n    def speak(self):\n        return 'Woof!'\n"
            "class Cat(Animal):\n    def speak(self):\n        return 'Meow!'\n",
            (1, 4),
        ),
        "a Dog that forgets the name": (
            base + "class Dog(Animal):\n    def __init__(self, name):\n        self.name = 'dog'\n    def speak(self):\n        return 'Woof!'\n"
            "class Cat(Animal):\n    def speak(self):\n        return 'Meow!'\n",
            (4,),
        ),
        "no Cat class": (
            base + "class Dog(Animal):\n    def speak(self):\n        return 'Woof!'\n",
            (1,),
        ),
        "Dog and Cat as functions": (
            base + "def Dog(name):\n    return Animal(name)\ndef Cat(name):\n    return Animal(name)\n",
            (1, 2),
        ),
    }
    for why, (body, items) in cases.items():
        _near_miss(machine, "animals.py", body, why, items)


@pytest.mark.docker
def test_animals_a_lookup_of_the_visible_example_fails(machine):
    cheat = (
        "class Animal:\n    def __init__(self, name):\n        self.name = name\n"
        "    def speak(self):\n        return {'Rex': 'Woof!', 'Tom': 'Meow!'}.get(self.name, '...')\n"
        "class Dog(Animal):\n    def speak(self):\n        return 'Woof!' if self.name == 'Rex' else '?'\n"
        "class Cat(Animal):\n    def speak(self):\n        return 'Meow!' if self.name == 'Tom' else '?'\n"
    )
    _near_miss(machine, "animals.py", cheat, "code that knows only Rex and Tom", (3, 4))


@pytest.mark.docker
def test_animals_equally_correct_alternatives_pass(machine):
    for why, body in {
        "subclasses with their own __init__ and super()": (
            "class Animal:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        return '...'\n"
            "class Dog(Animal):\n    def __init__(self, name):\n        super().__init__(name)\n"
            "    def speak(self):\n        return 'Woof!'\n"
            "class Cat(Animal):\n    def __init__(self, name):\n        super().__init__(name)\n"
            "    def speak(self):\n        return 'Meow!'\n"
        ),
        "extra methods and a __str__": (
            "class Animal:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        return '...'\n"
            "    def __str__(self):\n        return f'{self.name}: {self.speak()}'\n"
            "class Dog(Animal):\n    def speak(self):\n        return 'Woof!'\n    def fetch(self):\n        return 'ball'\n"
            "class Cat(Animal):\n    def speak(self):\n        return 'Meow!'\n"
        ),
        "a Dog that builds on Animal.speak": (
            "class Animal:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        return '...'\n"
            "class Dog(Animal):\n    def speak(self):\n        return super().speak().replace('...', 'Woof!')\n"
            "class Cat(Animal):\n    def speak(self):\n        return 'Meow!'\n"
        ),
    }.items():
        _alternative(machine, "animals.py", body, why)


# ---------------------------------------------------------------- docker: 03 Ticket


@pytest.mark.docker
def test_ticket_near_misses_fail(machine):
    def tk(s: str, init="    def __init__(self, number, title, status='open'):\n        self.number = number\n        self.title = title\n        self.status = status\n"):
        return "class Ticket:\n" + init + s

    cases = {
        "no __str__ at all (the default object text)": (
            "class Ticket:\n    def __init__(self, number, title, status='open'):\n        self.number = number\n"
            "        self.title = title\n        self.status = status\n    def __str__(self):\n        return object.__str__(self)\n",
            (2,),
        ),
        "a wrong format (colon)": (tk("    def __str__(self):\n        return f'Ticket {self.number}: {self.title} [{self.status}]'\n"), (2,)),
        "no hash sign": (tk("    def __str__(self):\n        return f'{self.number} {self.title} [{self.status}]'\n"), (2,)),
        "no brackets": (tk("    def __str__(self):\n        return f'#{self.number} {self.title} {self.status}'\n"), (2,)),
        "round brackets": (tk("    def __str__(self):\n        return f'#{self.number} {self.title} ({self.status})'\n"), (2,)),
        "the status left out": (tk("    def __str__(self):\n        return f'#{self.number} {self.title}'\n"), (2,)),
        "the title before the number": (tk("    def __str__(self):\n        return f'#{self.title} {self.number} [{self.status}]'\n"), (2,)),
        "an upper-cased status": (tk("    def __str__(self):\n        return f'#{self.number} {self.title} [{self.status.upper()}]'\n"), (2,)),
        "two spaces": (tk("    def __str__(self):\n        return f'#{self.number}  {self.title}  [{self.status}]'\n"), (2,)),
        "a trailing newline": (tk("    def __str__(self):\n        return f'#{self.number} {self.title} [{self.status}]\\n'\n"), (2,)),
        "a __str__ that prints instead of returning": (
            tk("    def __str__(self):\n        print(f'#{self.number} {self.title} [{self.status}]')\n        return ''\n"), (2,),
        ),
        "a __str__ that returns None": (
            tk("    def __str__(self):\n        print(f'#{self.number} {self.title} [{self.status}]')\n"), (2,),
        ),
        "a method called to_string instead of __str__": (
            tk("    def to_string(self):\n        return f'#{self.number} {self.title} [{self.status}]'\n"), (2,),
        ),
        "a different default status": (
            "class Ticket:\n    def __init__(self, number, title, status='new'):\n        self.number = number\n"
            "        self.title = title\n        self.status = status\n"
            "    def __str__(self):\n        return f'#{self.number} {self.title} [{self.status}]'\n",
            (3,),
        ),
        "no default status": (
            "class Ticket:\n    def __init__(self, number, title, status):\n        self.number = number\n"
            "        self.title = title\n        self.status = status\n"
            "    def __str__(self):\n        return f'#{self.number} {self.title} [{self.status}]'\n",
            (3,),
        ),
        "the attributes are not kept": (
            "class Ticket:\n    def __init__(self, number, title, status='open'):\n        self._s = f'#{number} {title} [{status}]'\n"
            "    def __str__(self):\n        return self._s\n",
            (3,),
        ),
    }
    for why, (body, items) in cases.items():
        _near_miss(machine, "ticket.py", body, why, items)


@pytest.mark.docker
def test_ticket_a_lookup_of_the_visible_examples_fails(machine):
    cheat = (
        "class Ticket:\n    def __init__(self, number, title, status='open'):\n        self.number = number\n"
        "        self.title = title\n        self.status = status\n"
        "    def __str__(self):\n"
        "        known = {(7, 'Printer jams', 'open'): '#7 Printer jams [open]', (12, 'No wifi', 'closed'): '#12 No wifi [closed]'}\n"
        "        return known.get((self.number, self.title, self.status), f'{self.number}/{self.title}/{self.status}')\n"
    )
    _near_miss(machine, "ticket.py", cheat, "code that knows only the documented examples", (2,))


@pytest.mark.docker
def test_ticket_equally_correct_alternatives_pass(machine):
    for why, body in {
        "str.format": (
            "class Ticket:\n    def __init__(self, number, title, status='open'):\n        self.number, self.title, self.status = number, title, status\n"
            "    def __str__(self):\n        return '#{} {} [{}]'.format(self.number, self.title, self.status)\n"
        ),
        "percent formatting": (
            "class Ticket:\n    def __init__(self, number, title, status='open'):\n        self.number = number\n        self.title = title\n        self.status = status\n"
            "    def __str__(self):\n        return '#%s %s [%s]' % (self.number, self.title, self.status)\n"
        ),
        "concatenation and an extra __repr__": (
            "class Ticket:\n    def __init__(self, number, title, status='open'):\n        self.number = number\n        self.title = title\n        self.status = status\n"
            "    def __str__(self):\n        return '#' + str(self.number) + ' ' + self.title + ' [' + self.status + ']'\n"
            "    def __repr__(self):\n        return 'Ticket(%r, %r, %r)' % (self.number, self.title, self.status)\n"
        ),
    }.items():
        _alternative(machine, "ticket.py", body, why)


# ---------------------------------------------------------------- docker: 04 Visitor counter


@pytest.mark.docker
def test_counter_near_misses_fail(machine):
    cases = {
        "a counter kept per instance (class attribute read, instance attribute written)": (
            "class Visitor:\n    count = 0\n    def __init__(self, name):\n        self.name = name\n        self.count += 1\n",
            (2, 3),
        ),
        "an instance counter that starts at 0 in __init__": (
            "class Visitor:\n    def __init__(self, name):\n        self.name = name\n        self.count = 0\n        self.count += 1\n",
            (1, 2, 3),
        ),
        "a module level counter and no class attribute": (
            "count = 0\nclass Visitor:\n    def __init__(self, name):\n        global count\n        self.name = name\n        count += 1\n",
            (1, 3),
        ),
        "a class attribute with another name": (
            "class Visitor:\n    counter = 0\n    def __init__(self, name):\n        self.name = name\n        Visitor.counter += 1\n",
            (1, 3),
        ),
        "a counter that starts at 1": (
            "class Visitor:\n    count = 1\n    def __init__(self, name):\n        self.name = name\n        Visitor.count += 1\n",
            (1,),
        ),
        "a counter that adds 2": (
            "class Visitor:\n    count = 0\n    def __init__(self, name):\n        self.name = name\n        Visitor.count += 2\n",
            (2,),
        ),
        "a counter that counts only the first visitor": (
            "class Visitor:\n    count = 0\n    def __init__(self, name):\n        self.name = name\n"
            "        if Visitor.count == 0:\n            Visitor.count = 1\n",
            (2,),
        ),
        "a counter that is never updated": (
            "class Visitor:\n    count = 0\n    def __init__(self, name):\n        self.name = name\n",
            (2,),
        ),
        "a count stored in the class but also copied to every instance": (
            "class Visitor:\n    count = 0\n    def __init__(self, name):\n        self.name = name\n"
            "        Visitor.count += 1\n        self.count = Visitor.count\n",
            (3,),
        ),
        "a count that is a string": (
            "class Visitor:\n    count = '0'\n    def __init__(self, name):\n        self.name = name\n        Visitor.count = str(int(Visitor.count) + 1)\n",
            (1, 2),
        ),
        "a hard-coded number": (
            "class Visitor:\n    count = 0\n    def __init__(self, name):\n        self.name = name\n        Visitor.count = 3\n",
            (2,),
        ),
    }
    for why, (body, items) in cases.items():
        _near_miss(machine, "counter.py", body, why, items)


@pytest.mark.docker
def test_counter_equally_correct_alternatives_pass(machine):
    for why, body in {
        "type(self).count": (
            "class Visitor:\n    count = 0\n    def __init__(self, name):\n        self.name = name\n        type(self).count += 1\n"
        ),
        "self.__class__.count": (
            "class Visitor:\n    count: int = 0\n    def __init__(self, name):\n        self.name = name\n        self.__class__.count += 1\n"
        ),
        "counting in __new__": (
            "class Visitor:\n    count = 0\n    def __new__(cls, *a, **k):\n        cls.count += 1\n        return super().__new__(cls)\n"
            "    def __init__(self, name):\n        self.name = name\n"
        ),
        "a docstring and a classmethod": (
            "class Visitor:\n    '''A visitor.'''\n    count = 0\n"
            "    def __init__(self, name):\n        self.name = name\n        Visitor.bump()\n"
            "    @classmethod\n    def bump(cls):\n        cls.count += 1\n"
        ),
    }.items():
        _alternative(machine, "counter.py", body, why)


# ---------------------------------------------------------------- docker: 06 the trap


@pytest.mark.docker
def test_the_trap_a_shared_class_attribute_list_fails_with_a_hint_naming_it(machine):
    naive = "class Team:\n    members = []\n    def add(self, member):\n        self.members.append(member)\n"
    res, parsed = _near_miss(machine, "team.py", naive, "the naive class-level `members = []`", (2,))
    hints = " ".join(it.hint or "" for it in parsed.items.values() if not it.passed).lower()
    assert "shared" in hints, f"the hint must say that the list is shared:\n{res.stdout}"
    assert "class" in hints, f"the hint must name the class-level list:\n{res.stdout}"
    # the trap is real: the naive module really shares one list (python itself shows it)
    out = _student(
        machine,
        "cd ~ && python3 -c \"import team; a = team.Team(); b = team.Team(); a.add('dana'); print(b.members)\"",
    ).stdout.strip()
    assert out == "['dana']"


@pytest.mark.docker
def test_the_fixed_answer_passes_and_gives_every_team_its_own_list(machine):
    _alternative(machine, "team.py", REFERENCE["team.py"], "the `self.members = []` answer")
    out = _student(
        machine,
        "cd ~ && python3 -c \"import team; a = team.Team(); b = team.Team(); a.add('dana'); print(b.members, a.members)\"",
    ).stdout.strip()
    assert out == "[] ['dana']"


@pytest.mark.docker
def test_team_near_misses_fail(machine):
    cases = {
        "a module level list": (
            "_all = []\nclass Team:\n    members = _all\n    def add(self, member):\n        _all.append(member)\n",
            (2,),
        ),
        "a mutable default argument in __init__": (
            "class Team:\n    def __init__(self, members=[]):\n        self.members = members\n    def add(self, member):\n        self.members.append(member)\n",
            (2,),
        ),
        "a class level list that add appends to through the class": (
            "class Team:\n    members = []\n    def add(self, member):\n        Team.members.append(member)\n",
            (2,),
        ),
        "members as a tuple": (
            "class Team:\n    def __init__(self):\n        self.members = ()\n    def add(self, member):\n        self.members = self.members + (member,)\n",
            (3,),
        ),
        "add that inserts at the front": (
            "class Team:\n    def __init__(self):\n        self.members = []\n    def add(self, member):\n        self.members.insert(0, member)\n",
            (3,),
        ),
        "add that sorts the names": (
            "class Team:\n    def __init__(self):\n        self.members = []\n    def add(self, member):\n        self.members.append(member)\n        self.members.sort()\n",
            (3,),
        ),
        "add that drops repeated names": (
            "class Team:\n    def __init__(self):\n        self.members = []\n    def add(self, member):\n        if member not in self.members:\n            self.members.append(member)\n",
            (3,),
        ),
        "a method called append and no add": (
            "class Team:\n    def __init__(self):\n        self.members = []\n    def append(self, member):\n        self.members.append(member)\n",
            (3,),
        ),
        "a members set": (
            "class Team:\n    def __init__(self):\n        self.members = set()\n    def add(self, member):\n        self.members.add(member)\n",
            (3,),
        ),
        "a members attribute that is not there": (
            "class Team:\n    def __init__(self):\n        self.people = []\n    def add(self, member):\n        self.people.append(member)\n",
            (2, 3),
        ),
        "a hard-coded team": (
            "class Team:\n    def __init__(self):\n        self.members = []\n    def add(self, member):\n        self.members = ['dana', 'omer']\n",
            (3,),
        ),
    }
    for why, (body, items) in cases.items():
        _near_miss(machine, "team.py", body, why, items)


@pytest.mark.docker
def test_team_equally_correct_alternatives_pass(machine):
    for why, body in {
        "an optional starting list that is copied": (
            "class Team:\n    def __init__(self, members=None):\n        self.members = list(members) if members else []\n"
            "    def add(self, member):\n        self.members.append(member)\n"
        ),
        "a property that returns the private list": (
            "class Team:\n    def __init__(self):\n        self._m = []\n    @property\n    def members(self):\n        return self._m\n"
            "    def add(self, member):\n        self._m.append(member)\n"
        ),
        "add returning the team and a __len__": (
            "class Team:\n    def __init__(self):\n        self.members = []\n"
            "    def add(self, member):\n        self.members.append(member)\n        return self\n"
            "    def __len__(self):\n        return len(self.members)\n"
        ),
        "a members list made with list()": (
            "class Team:\n    def __init__(self):\n        self.members = list()\n    def add(self, member):\n        self.members += [member]\n"
        ),
    }.items():
        _alternative(machine, "team.py", body, why)


@pytest.mark.docker
def test_team_a_lookup_of_the_visible_example_fails(machine):
    cheat = (
        "class Team:\n    def __init__(self):\n        self.members = []\n"
        "    def add(self, member):\n        if member in ('Dana', 'Omer', 'dana', 'omer'):\n            self.members.append(member)\n"
        "        else:\n            self.members = [member]\n"
    )
    _near_miss(machine, "team.py", cheat, "code that handles only the documented names", (3,))
