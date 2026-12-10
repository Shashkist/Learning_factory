"""Acceptance tests for incident #921, review round 1: three wrong answers that still pass python-6 checks.

General rule: every wrong answer that a checklist line rules out must be told apart in every check run, by
construction, never by the random draws or by an accident of the filesystem.

1. 04-disk-report, "folders are not listed": a script that walks `dirs + files` and sorts them by `getsize` lists
   a folder when the folder's own size ranks in the top five. On the /tmp tmpfs an empty folder reports 60 bytes
   and the generator draws every file at 1000 bytes or more, so no folder ever ranks and the wrong script passes.
   Every check run needs one fixture whose files are so small that a folder's own size ranks in the top five.
   The 60 bytes are an assumption of the deterministic case; a docker case measures a folder in /tmp on the
   real lab image and fails if the assumption is wrong.
2. 05-log-summary, "all three counters shown, zero included": a script that prints only the counters that are
   present, in the fixed order ERROR, WARN, INFO, passes a run when no counted day has a zero counter. Every run
   needs, by construction, a counted day with ERROR=0 and another with WARN=0.
3. 03-rename, "the modification date": the BUILD sets atime equal to mtime, so a script that uses `getatime`
   passes every run. Every hidden file needs an access time on a different date than its modification time.

Deterministic cases (no Docker, they run in cloud sessions) are built on the checks' own generators (the same loader
as the first #921 exam). A failing seed is printed, `Random(seed)` reproduces it. Docker cases (marker `docker`, run in
CI) run the wrong answers on the lab as it runs: each must fail every run, the solutions must still pass.
"""
# ruff: noqa: F811, E501
import json
import os
import re
import sys
import tempfile
import time

import pytest
from test_issue_687_python_6_lab import (  # noqa: F401  (fixtures are used by name)
    _check,
    _clean_script,
    _docker,
    _setup,
    _solve,
    _student,
    _write_script,
    docker_available,
    image,
    machine,
    runtime_flag,
)
from test_issue_921_python_6_random_fixtures import (
    HANDS_ON,
    SEED_SWEEP,
    _check_ns,
    _must_fail_every_run,
    _run_fixtures,
    _specs,
    _timed_check,
    _visible_names,
)

TMPFS_FOLDER_SIZE = 60  # bytes an empty folder reports in /tmp (measured under Docker by a case below)
BUILD_SEEDS = 30
SOLUTION_RUNS = 5
DAY = 86400

# ---------------------------------------------------------------- the wrong answers

FOLDERS_OWN_SIZE = (
    "import os\nimport sys\nroot = sys.argv[1]\nfound = []\n"
    "for base, dirs, files in os.walk(root):\n    for n in dirs + files:\n"
    "        p = os.path.join(base, n)\n        found.append((os.path.getsize(p), os.path.relpath(p, root)))\n"
    "found.sort(key=lambda t: -t[0])\nfor s, r in found[:5]:\n    print(s, r)"
)
RENAME_ATIME = (
    "import os\nimport sys\nimport time\nd = sys.argv[1]\n"
    "for n in os.listdir(d):\n    p = os.path.join(d, n)\n"
    "    if os.path.isfile(p) and n.endswith('.txt'):\n"
    "        t = time.strftime('%Y-%m-%d', time.gmtime(os.path.getatime(p)))\n"
    "        os.rename(p, os.path.join(d, t + '_' + n))"
)
LOG_SKIP_ZERO_FIXED = (
    "import sys\ndays = {}\nfor line in open(sys.argv[1]):\n    f = line.split()\n"
    "    if len(f) >= 3 and f[2] in ('ERROR', 'WARN', 'INFO'):\n"
    "        c = days.setdefault(f[0], {})\n        c[f[2]] = c.get(f[2], 0) + 1\n"
    "for day in sorted(days):\n    c = days[day]\n"
    "    print(day, *['%s=%d' % (k, c[k]) for k in ('ERROR', 'WARN', 'INFO') if k in c])"
)


# ---------------------------------------------------------------- 1: 04-disk-report, folders by their own size


def _wrong_top_five(spec: dict) -> list:
    """What the folders-by-own-size script prints: folders (60 bytes each) and files together, biggest five."""
    dirs = set(spec["dirs"])
    for rel, _size, _ts in spec["files"]:
        parts = rel.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            dirs.add("/".join(parts[:i]))
    both = [(TMPFS_FOLDER_SIZE, d, "dir") for d in sorted(dirs)] + [(f[1], f[0], "file") for f in spec["files"]]
    both.sort(key=lambda t: -t[0])
    return both[:5]


def test_disk_report_every_check_run_has_a_fixture_where_a_folder_ranks_in_the_top_five():
    broken = []
    for seed in range(SEED_SWEEP):
        caught = False
        for fx in _run_fixtures("04-disk-report", seed):
            (spec,) = list(_specs(fx))
            files_above = sum(1 for f in spec["files"] if f[1] >= TMPFS_FOLDER_SIZE)
            wrong = _wrong_top_five(spec)
            if files_above <= 4 and any(kind == "dir" for _, _, kind in wrong):
                caught = True
        if not caught:
            broken.append(seed)
    assert not broken, (
        f"{len(broken)} of {SEED_SWEEP} check runs (first seeds {broken[:8]}) have no fixture in which a folder's own "
        f"size (assumed {TMPFS_FOLDER_SIZE} bytes) ranks in the top five: a script that lists folders by their own "
        "size passes those runs (checklist item 3, folders are not listed)"
    )


def test_disk_report_the_folder_trap_fixture_keeps_all_file_sizes_distinct_and_the_right_answer_files_only():
    for seed in range(300):
        for fx in _run_fixtures("04-disk-report", seed):
            (spec,) = list(_specs(fx))
            sizes = [f[1] for f in spec["files"]]
            assert len(set(sizes)) == len(sizes), f"seed {seed}: two files of one size make the top five ambiguous"
            assert len(fx["top"]) == 5 and all(isinstance(t[1], str) and "." in t[1] for t in fx["top"]), (
                f"seed {seed}: the expected top five has to be five files"
            )


@pytest.mark.docker
def test_a_folder_in_tmp_reports_the_size_the_deterministic_case_assumes(machine):
    res = _student(machine, "d=$(mktemp -d /tmp/lfr1.XXXXXX) && mkdir \"$d/a\" && stat -c '%s' \"$d/a\"; rm -rf \"$d\"")
    assert res.returncode == 0, res.stderr
    size = int(res.stdout.split()[-1])
    assert size <= TMPFS_FOLDER_SIZE, (
        f"an empty folder in /tmp reports {size} bytes on the lab image, the deterministic case assumes at most "
        f"{TMPFS_FOLDER_SIZE}: update TMPFS_FOLDER_SIZE"
    )


@pytest.mark.docker
def test_disk_report_that_lists_folders_by_their_own_size_fails_every_run(machine):
    _must_fail_every_run(
        machine, "disk_report.py", FOLDERS_OWN_SIZE, "lists folders by their own size", 3, "five biggest"
    )


@pytest.mark.docker
def test_disk_report_solution_still_passes_with_the_folder_fixture(machine):
    _setup(machine, "04-disk-report")
    _solve(machine, "04-disk-report")
    for _ in range(SOLUTION_RUNS):
        res, parsed = _timed_check(machine, "04-disk-report")
        assert res.returncode == 0 and parsed.passed and "FAIL" not in res.stdout, res.stdout[:1500]


# ---------------------------------------------------------------- 2: 05-log-summary, zero counters left out


def _counted(text: str) -> dict:
    days: dict = {}
    for line in text.split("\n"):
        f = line.split()
        if len(f) >= 3 and f[2] in ("ERROR", "WARN", "INFO"):
            days.setdefault(f[0], {"ERROR": 0, "WARN": 0, "INFO": 0})[f[2]] += 1
    return days


def test_every_log_check_run_has_a_counted_day_with_a_zero_counter():
    passing = []
    for seed in range(SEED_SWEEP):
        caught = False
        for fx in _run_fixtures("05-log-summary", seed):
            (spec,) = list(_specs(fx))
            if any(0 in c.values() for c in _counted(spec["files"][0][1]).values()):
                caught = True
        if not caught:
            passing.append(seed)
    assert not passing, (
        f"{len(passing)} of {SEED_SWEEP} check runs (first seeds {passing[:8]}) have no counted day with a zero "
        "counter: a script that leaves out the zero counters (fixed order, only the ones present) passes those runs"
    )


def test_every_log_check_run_has_one_day_without_errors_and_one_without_warnings():
    # By construction, not by chance: the two orders "ERROR missing" and "WARN missing" are both exercised.
    broken = []
    for seed in range(SEED_SWEEP):
        no_error = no_warn = False
        for fx in _run_fixtures("05-log-summary", seed):
            (spec,) = list(_specs(fx))
            counts = _counted(spec["files"][0][1]).values()
            no_error = no_error or any(c["ERROR"] == 0 for c in counts)
            no_warn = no_warn or any(c["WARN"] == 0 for c in counts)
        if not (no_error and no_warn):
            broken.append(seed)
    assert not broken, f"check runs without a day with ERROR=0 and a day with WARN=0: {len(broken)}, seeds {broken[:8]}"


@pytest.mark.docker
def test_log_summary_that_leaves_out_the_zero_counters_fails_every_run(machine):
    _must_fail_every_run(
        machine, "log_summary.py", LOG_SKIP_ZERO_FIXED, "leaves out the zero counters", 3, "zero"
    )


# ---------------------------------------------------------------- 3: 03-rename, access time instead of modification time


def _build_hidden_files(spec: dict, root: str) -> None:
    """Run the check's own BUILD (the code that writes the fixture) on a temp folder, as the check does."""
    ns = _check_ns("03-rename")
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(spec, fh)
        path = fh.name
    argv, sys.argv = sys.argv, ["build", path, root]
    try:
        exec(compile(ns["BUILD"], "03-rename/BUILD", "exec"), {"__name__": "build"})
    finally:
        sys.argv = argv
        os.unlink(path)


def _utc_date(ts: float) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(ts))


def test_every_hidden_rename_file_has_an_access_date_that_differs_from_its_modification_date():
    same = []
    checked = 0
    for seed in range(BUILD_SEEDS):
        for k, fx in enumerate(_run_fixtures("03-rename", seed)):
            (spec,) = list(_specs(fx))
            with tempfile.TemporaryDirectory() as root:
                _build_hidden_files(spec, root)
                for rel, _body, ts in spec["files"]:
                    st = os.stat(os.path.join(root, rel))
                    checked += 1
                    assert _utc_date(st.st_mtime) == _utc_date(ts), f"seed {seed}: the BUILD changed the mtime of {rel}"
                    if _utc_date(st.st_atime) == _utc_date(st.st_mtime) or int(st.st_atime) == int(st.st_mtime):
                        same.append((seed, k, rel))
    assert checked > BUILD_SEEDS
    assert not same, (
        f"{len(same)} hidden files have an access date equal to the modification date (first: {same[:5]}): a script "
        "that uses os.path.getatime instead of getmtime renames them the same way and passes the check"
    )


@pytest.mark.docker
def test_rename_that_uses_the_access_time_fails_every_run(machine):
    _must_fail_every_run(machine, "rename.py", RENAME_ATIME, "uses the access time", 3, "modification")


@pytest.mark.docker
def test_rename_solution_still_passes_with_the_access_times(machine):
    _setup(machine, "03-rename")
    _solve(machine, "03-rename")
    for _ in range(SOLUTION_RUNS):
        res, parsed = _timed_check(machine, "03-rename")
        assert res.returncode == 0 and parsed.passed and "FAIL" not in res.stdout, res.stdout[:1500]


@pytest.mark.docker
def test_log_summary_solution_still_passes_with_the_zero_counter_fixture(machine):
    _setup(machine, "05-log-summary")
    _solve(machine, "05-log-summary")
    for _ in range(SOLUTION_RUNS):
        res, parsed = _timed_check(machine, "05-log-summary")
        assert res.returncode == 0 and parsed.passed and "FAIL" not in res.stdout, res.stdout[:1500]


# ---------------------------------------------------------------- non-blocking: SEEN covers the visible names


@pytest.mark.parametrize("task_id", HANDS_ON)
def test_the_seen_words_of_each_check_cover_the_alphabetic_parts_of_every_visible_name(task_id):
    seen = tuple(_check_ns(task_id)["SEEN"])
    names: set = set()
    for t in HANDS_ON:
        names |= _visible_names(t)
    uncovered = sorted(n for n in names if re.search(r"[a-z]{3,}", n) and not any(w in n for w in seen))
    assert not uncovered, (
        f"{task_id}: visible names that contain no word of its SEEN tuple: {uncovered}; a hidden word can spell "
        "such a name (the generator only keeps words that hold none of the SEEN words) and reuse visible data"
    )
