"""Acceptance tests for incident #921: the python-6 checks pass a wrong answer by chance (random hidden fixtures).

Main CI run 48518271264 (docker shard 6) went red twice in the #687 exam:

* 04-disk-report: "the hidden fixtures reuse the visible data ('old')". The hidden names are random words and
  the #687 probe looks for the visible names as text inside them. The random letters can spell `old` (the
  visible folder `data/docs/old`), so the generator can reproduce visible data.
* 05-log-summary: "check.sh exits 0 for does not sort the days". The fixture shuffles its lines. A script that
  prints the days in the order it first meets them passes whenever that order happens to be sorted, and the
  random day set (the first day has no counted level) can shrink to two counted days, where the first-seen order
  is always oldest-first or newest-first. A student's wrong answer can pass the same way.

This exam is built on the checks' own generators and on the lab as it runs.

Deterministic cases (no Docker, they run in cloud sessions)
    The embedded python of each `check.sh` (the heredoc between `<<'PY'` and `PY`) is loaded with the real code
    (only the final `main()` is cut, `pwd` is stubbed because the check runs as root in the container, and the
    check's `rng` is replaced by a seeded `random.Random`, USED is cleared as a fresh check run does). `make(k)`
    is then called for every fixture of a check run. Every case sweeps seeds, so it fails on a reachable seed, not
    by luck of one draw. A failing seed is printed, `Random(seed)` reproduces it.

    1. no hidden name or file path of any python-6 task contains any name of the visible data of setup.sh
       (the #687 probe is a substring test), and no hidden log line equals a visible log line
    2. 05-log-summary: every check run has a fixture with at least 3 counted days whose first-seen order is
       neither oldest-first nor newest-first
    3. survey of the other tasks (listed below): 04 (a script that does not go deeper than one sub-folder level
       passes when no fixture of a run has a top-five file two folders down) and 06 (a script that ignores
       --days and uses one constant passes when every fixture of a run uses that constant)

Tasks surveyed for a chance pass: 02-organize (extension set, upper-case extension, `.tar.` name and the
    extension-less names are built by construction in every fixture: no chance pass found), 03-rename (the file
    set is fixed in structure, dates are random per file: none), 04-disk-report (found: depth), 05-log-summary
    (found: order), 06-cleanup (found: --days is the same in every fixture of a run).

Docker cases (marker `docker`, run in CI): stability controls. The near-miss scenarios run many times on the same
    machine (the check builds new hidden fixtures every run): the wrong scripts must fail every run, with the
    check's own FAIL line, and the reference solutions must pass every run, each run under the 15 s budget.
"""
# ruff: noqa: F811, E501
import random
import re
import sys
import types
from unittest import mock

import pytest
from test_issue_687_python_6_lab import (  # noqa: F401  (fixtures are used by name)
    LAB_DIR,
    _as_root,
    _check,
    _clean_script,
    _docker,
    _setup,
    _solve,
    _student,
    _text,
    _write_script,
    docker_available,
    image,
    machine,
    runtime_flag,
)

SEEDS = 2000
SEED_SWEEP = 20000
RUNS = 20
BUDGET = 15.0
TASKS_DIR = LAB_DIR / "tasks"
HANDS_ON = ["02-organize", "03-rename", "04-disk-report", "05-log-summary", "06-cleanup"]
ROOTS = {"data", "downloads", "documents", "scratch", "app.log"}


# ---------------------------------------------------------------- the check's own generator


def _load_check(task_id: str) -> dict:
    """The python of check.sh with its real generator code, ready to call make(k) on a seeded rng."""
    text = (TASKS_DIR / task_id / "check.sh").read_text(encoding="utf-8")
    m = re.search(r"<<'PY'\n(.*?)\nPY\n", text, re.S)
    assert m, f"{task_id}: no embedded python found in check.sh"
    src = m.group(1).rstrip()
    assert src.endswith("main()"), f"{task_id}: the embedded python no longer ends with main()"
    src = src[: -len("main()")]
    fake_pwd = types.ModuleType("pwd")
    fake_pwd.getpwnam = lambda name: types.SimpleNamespace(pw_uid=1001, pw_gid=1001)
    ns: dict = {"__name__": "check_" + task_id.replace("-", "_")}
    with mock.patch.dict(sys.modules, {"pwd": fake_pwd}):
        exec(compile(src, f"{task_id}/check.sh", "exec"), ns)
    for need in ("make", "rng", "USED", "NFIX"):
        assert need in ns, f"{task_id}: the check has no `{need}` any more, the exam needs a new hook"
    return ns


_CACHE: dict = {}


def _check_ns(task_id: str) -> dict:
    if task_id not in _CACHE:
        _CACHE[task_id] = _load_check(task_id)
    return _CACHE[task_id]


def _run_fixtures(task_id: str, seed: int) -> list:
    """The fixtures of one check run, as the check builds them with Random(seed)."""
    ns = _check_ns(task_id)
    ns["USED"].clear()
    ns["rng"] = random.Random(seed)
    return [ns["make"](k) for k in range(ns["NFIX"])]


def _specs(obj):
    """Every fixture spec ({dirs, files, dirtimes}) inside whatever make() returned."""
    if isinstance(obj, dict):
        if "files" in obj and "dirs" in obj:
            yield obj
        else:
            for v in obj.values():
                yield from _specs(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _specs(v)


# ---------------------------------------------------------------- the visible data of setup.sh


def _visible_names(task_id: str) -> set:
    """Names of files and folders the student sees (the roots themselves are not counted)."""
    text = (TASKS_DIR / task_id / "setup.sh").read_text(encoding="utf-8")
    names: set = set()
    paths: list = []
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"mk (\S+) ", s) or re.match(r"touch -d \"[^\"]*\" (\S+)", s)
        if m:
            paths.append(m.group(1))
        m = re.match(r"mkdir (?:-p )?(.+)", s)
        if m:
            paths += m.group(1).split()
        m = re.match(r"for f in ([^;]+); do", s)
        if m:
            paths += m.group(1).split()
    for p in paths:
        for part in p.strip("\"'").split("/"):
            if part and "$" not in part and part not in ROOTS:
                names.add(part)
    return names


def _visible_log_lines() -> list:
    text = (TASKS_DIR / "05-log-summary" / "setup.sh").read_text(encoding="utf-8")
    return re.findall(r'"(20\d\d-\d\d-\d\d \d\d:\d\d:\d\d [^"]+)"', text)


def test_the_visible_names_are_read_from_the_setup_scripts():
    # Guards the exam's own parsing: the names the student sees, as the #687 probe lists them.
    assert {"old", "docs", "photos", "song.mp3", "draft.doc"} <= _visible_names("04-disk-report")
    assert {"old-stuff", "trip.txt"} <= _visible_names("03-rename")
    assert {"cache", "index", "thumbs.db"} <= _visible_names("06-cleanup")
    assert {"todo", "backup.tar.gz"} <= _visible_names("02-organize")
    assert len(_visible_log_lines()) >= 10


# ---------------------------------------------------------------- 1: hidden fixtures never reuse visible data


@pytest.mark.parametrize("task_id", HANDS_ON)
def test_hidden_fixtures_never_reuse_the_visible_names(task_id):
    visible = _visible_names(task_id) | _visible_names("04-disk-report") | _visible_names("06-cleanup")
    visible |= _visible_names("03-rename") | _visible_names("02-organize")
    clashes = []
    for seed in range(SEEDS):
        for fx in _run_fixtures(task_id, seed):
            for spec in _specs(fx):
                hidden = [str(f[0]) for f in spec["files"]] + [str(d) for d in spec["dirs"]]
                hidden += [str(d) for d in spec.get("dirtimes", {})]
                for path in hidden:
                    for v in visible:
                        if v in path:
                            clashes.append((seed, v, path))
        if len(clashes) >= 5:
            break
    assert not clashes, (
        f"{task_id}: the hidden fixtures reuse the visible data. (seed, visible name, hidden path): {clashes[:5]}; "
        "reproduce with random.Random(seed) driving the check's make()"
    )


def test_hidden_log_lines_never_equal_a_visible_log_line():
    visible = set(_visible_log_lines())
    for seed in range(SEEDS):
        for fx in _run_fixtures("05-log-summary", seed):
            for spec in _specs(fx):
                for f in spec["files"]:
                    lines = set(str(f[1]).split("\n"))
                    assert not (lines & visible), f"seed {seed}: a hidden log line equals a visible one"


# ---------------------------------------------------------------- 2: 05, the first-seen order of the days


def _first_seen_days(text: str) -> list:
    seen: list = []
    for line in text.split("\n"):
        f = line.split()
        if len(f) >= 3 and f[2] in ("ERROR", "WARN", "INFO") and f[0] not in seen:
            seen.append(f[0])
    return seen


def test_log_fixture_helper_reads_the_visible_log_in_file_order():
    lines = _visible_log_lines()
    assert _first_seen_days("\n".join(lines)) == ["2024-03-04", "2024-03-05", "2024-03-06", "2024-03-07"]


def test_every_log_check_run_has_a_fixture_with_a_scrambled_day_order():
    broken = []
    for seed in range(SEED_SWEEP):
        good = False
        for fx in _run_fixtures("05-log-summary", seed):
            (spec,) = list(_specs(fx))
            (entry,) = spec["files"]
            days = _first_seen_days(entry[1])
            if len(days) >= 3 and days != sorted(days) and days != sorted(days, reverse=True):
                good = True
        if not good:
            broken.append(seed)
    assert not broken, (
        f"{len(broken)} of {SEED_SWEEP} check runs (first seeds {broken[:8]}) have no fixture with at least 3 counted "
        "days whose first-seen order is neither oldest first nor newest first: a script that does not sort the days, "
        "or sorts them newest first, passes those runs by chance"
    )


def test_every_log_fixture_has_enough_counted_days_to_tell_the_orders_apart():
    # A run can only tell the orders apart with at least 3 counted days somewhere: the first day counts nothing.
    short = []
    for seed in range(SEED_SWEEP):
        counted = [len(_first_seen_days(next(iter(_specs(fx)))["files"][0][1])) for fx in _run_fixtures("05-log-summary", seed)]
        if max(counted) < 3:
            short.append(seed)
    assert not short, f"check runs without a fixture of 3 counted days: seeds {short[:8]}"


# ---------------------------------------------------------------- 3: survey of the other tasks


def test_disk_report_every_check_run_has_a_top_five_file_two_folders_down():
    # "does not go deeper than one level of sub-folders" prints the right top five whenever no fixture of the run
    # has a top-five file in a folder inside a folder.
    broken = []
    for seed in range(SEED_SWEEP):
        deep = False
        for fx in _run_fixtures("04-disk-report", seed):
            (spec,) = list(_specs(fx))
            top = sorted(((f[1], f[0]) for f in spec["files"]), reverse=True)[:5]
            if any(rel.count("/") >= 2 for _, rel in top):
                deep = True
        if not deep:
            broken.append(seed)
    assert not broken, (
        f"{len(broken)} of {SEED_SWEEP} check runs (first seeds {broken[:8]}) have no fixture with a top-five file two "
        "folders down: a script that only looks one sub-folder level deep passes them by chance"
    )


def test_disk_report_every_check_run_needs_a_sub_folder_to_find_a_top_five_file():
    # "does not go into sub-folders" at all.
    broken = []
    for seed in range(SEED_SWEEP):
        sub = False
        for fx in _run_fixtures("04-disk-report", seed):
            (spec,) = list(_specs(fx))
            top = sorted(((f[1], f[0]) for f in spec["files"]), reverse=True)[:5]
            if any("/" in rel for _, rel in top):
                sub = True
        if not sub:
            broken.append(seed)
    assert not broken, f"check runs where the top five is all top-level files: seeds {broken[:8]}"


def test_cleanup_every_check_run_uses_more_than_one_days_value():
    # A script that ignores --days and always uses one constant passes the age rules in every fixture
    # whose N equals that constant; with the same N in every fixture of a run it passes the whole run.
    same = []
    for seed in range(SEED_SWEEP):
        values = {fx["days"] for fx in _run_fixtures("06-cleanup", seed)}
        if len(values) < 2:
            same.append((seed, sorted(values)))
    assert not same, (
        f"{len(same)} of {SEED_SWEEP} check runs (first: {same[:5]}) use the same --days N in every fixture, so a "
        "script that always uses that number passes by chance"
    )


# ---------------------------------------------------------------- docker: stability controls

SORT_START = "import sys\ndays = {}\nfor line in open(sys.argv[1]):\n    f = line.split()\n"
SORT_OUT = (
    "for day in {order}:\n    c = days[day]\n"
    "    print(day, 'ERROR=%d' % c['ERROR'], 'WARN=%d' % c['WARN'], 'INFO=%d' % c['INFO'])"
)


def _log_script(order: str) -> str:
    return (
        SORT_START + "    if len(f) >= 3 and f[2] in ('ERROR', 'WARN', 'INFO'):\n"
        "        c = days.setdefault(f[0], {'ERROR': 0, 'WARN': 0, 'INFO': 0})\n"
        "        c[f[2]] += 1\n" + SORT_OUT.format(order=order)
    )


def _timed_check(machine: str, task_id: str):
    """One check run; the time is taken inside the container, so the docker exec round trips do not count."""
    from test_issue_687_python_6_lab import _n_items, _task_dir

    from app.content import parse_check_output

    res = _docker(
        "exec", "-i", machine, "sh", "-c",
        's=$(date +%s); sh -s; rc=$?; e=$(date +%s); echo "ELAPSED=$((e - s))" >&2; exit $rc',
        check=False, timeout=60, stdin=_text(_task_dir(task_id) / "check.sh"),
    )
    m = re.search(r"ELAPSED=(\d+)", res.stderr)
    assert m, f"{task_id}: no elapsed time from the container: {res.stderr[:300]}"
    took = int(m.group(1))
    assert took < BUDGET, f"{task_id}: one check run took {took} s inside the container, the budget is {BUDGET:.0f} s"
    return res, parse_check_output(res.stdout, res.returncode, _n_items(task_id))


def _fail_lines(res) -> list:
    return [ln for ln in res.stdout.splitlines() if ln.startswith("FAIL")]


def _must_fail_every_run(machine: str, script: str, body: str, why: str, item: int, hint_word: str):
    from test_issue_687_python_6_lab import _task_of

    task_id = _task_of(script)
    _setup(machine, task_id)
    r = _student(machine, _write_script(script, body))
    assert r.returncode == 0, r.stderr
    for n in range(RUNS):
        res, parsed = _timed_check(machine, task_id)
        assert res.returncode != 0 and _fail_lines(res), (
            f"{task_id}: check.sh exits {res.returncode} for {why} on run {n + 1} of {RUNS}:\n{res.stdout[:1500]}"
        )
        assert item in parsed.items and not parsed.items[item].passed, (
            f"{task_id}: item {item} did not fail for {why} on run {n + 1} of {RUNS}:\n{res.stdout[:1500]}"
        )
        hint = (parsed.items[item].hint or "").lower()
        assert hint_word in hint, f"{task_id}: the FAIL {item} hint for {why} does not say `{hint_word}`: {hint!r}"


@pytest.mark.docker
def test_log_summary_that_does_not_sort_the_days_fails_every_run(machine):
    _must_fail_every_run(machine, "log_summary.py", _log_script("days"), "does not sort the days", 4, "oldest")


@pytest.mark.docker
def test_log_summary_that_sorts_the_days_newest_first_fails_every_run(machine):
    _must_fail_every_run(
        machine, "log_summary.py", _log_script("sorted(days, reverse=True)"), "sorts the days newest first", 4, "oldest"
    )


@pytest.mark.docker
def test_log_summary_solution_passes_every_run_inside_the_budget(machine):
    _setup(machine, "05-log-summary")
    _solve(machine, "05-log-summary")
    for _ in range(RUNS):
        res, parsed = _timed_check(machine, "05-log-summary")
        assert res.returncode == 0 and parsed.passed and "FAIL" not in res.stdout, res.stdout[:1500]


@pytest.mark.docker
def test_disk_report_solution_passes_every_run_inside_the_budget(machine):
    _setup(machine, "04-disk-report")
    _solve(machine, "04-disk-report")
    for _ in range(RUNS):
        res, parsed = _timed_check(machine, "04-disk-report")
        assert res.returncode == 0 and parsed.passed and "FAIL" not in res.stdout, res.stdout[:1500]


@pytest.mark.docker
def test_disk_report_that_does_not_go_into_sub_folders_fails_every_run(machine):
    body = (
        "import os\nimport sys\nroot = sys.argv[1]\n"
        "found = [(os.path.getsize(os.path.join(root, n)), n) for n in os.listdir(root) if os.path.isfile(os.path.join(root, n))]\n"
        "found.sort(key=lambda t: -t[0])\nfor s, r in found[:5]:\n    print(s, r)"
    )
    _must_fail_every_run(machine, "disk_report.py", body, "does not go into sub-folders", 3, "five biggest")


@pytest.mark.docker
def test_disk_report_that_stops_one_folder_level_down_fails_every_run(machine):
    body = (
        "import os\nimport sys\nroot = sys.argv[1]\nfound = []\n"
        "for base, dirs, files in os.walk(root):\n"
        "    for n in files:\n        p = os.path.join(base, n)\n"
        "        rel = os.path.relpath(p, root)\n"
        "        if rel.count(os.sep) <= 1:\n            found.append((os.path.getsize(p), rel))\n"
        "found.sort(key=lambda t: -t[0])\nfor s, r in found[:5]:\n    print(s, r)"
    )
    _must_fail_every_run(machine, "disk_report.py", body, "stops one folder level down", 3, "five biggest")


@pytest.mark.docker
def test_cleanup_that_ignores_days_and_always_uses_30_fails_every_run(machine):
    body = _clean_script().replace("days = int(args[args.index('--days') + 1])", "days = 30")
    assert "days = 30" in body
    from test_issue_687_python_6_lab import _task_of

    task_id = _task_of("cleanup.py")
    _setup(machine, task_id)
    r = _student(machine, _write_script("cleanup.py", body))
    assert r.returncode == 0, r.stderr
    for n in range(RUNS):
        res, parsed = _timed_check(machine, task_id)
        assert res.returncode != 0 and _fail_lines(res), (
            f"{task_id}: check.sh exits {res.returncode} for a script that ignores --days on run {n + 1} of {RUNS}:\n{res.stdout[:1500]}"
        )


@pytest.mark.docker
def test_cleanup_solution_passes_every_run_inside_the_budget(machine):
    _setup(machine, "06-cleanup")
    _solve(machine, "06-cleanup")
    for _ in range(RUNS):
        res, parsed = _timed_check(machine, "06-cleanup")
        assert res.returncode == 0 and parsed.passed and "FAIL" not in res.stdout, res.stdout[:1500]
