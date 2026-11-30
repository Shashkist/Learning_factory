"""Acceptance tests for issue #774 (D223, on D202, D204, D217): the docker exam shards are packed
by measured seconds per file, not by case count alone.

Interface pinned here (the implementer builds to it)

scripts/ci/docker_shard_times.json: {"seconds_per_case": <number>, "files": {"tests/acceptance/
  <file>.py": <seconds>, ...}}, paths relative to the pytest rootdir (labs/manager), forward
  slashes.
scripts/ci/docker_shard.py: partition(counts, shards, times=None, per_case=None). The weight of a
  file is times[path] when present, else counts[path] * per_case; times or per_case None means
  plain counts. Files sorted by (-weight, path), each onto the shard with the smallest total
  weight so far, ties to the lowest shard. The plugin reads the table from
  LF_DOCKER_SHARD_TIMES=<file> when set (a missing or malformed file there makes pytest exit
  non-zero with a message naming LF_DOCKER_SHARD_TIMES and run nothing), else the committed
  docker_shard_times.json beside the plugin, else counts only. Manifest keys shard, shards, files
  stay. Every file absent from the table packs exactly as by count.
scripts/ci/docker_shard_times.py <dir>: rebuilds the table from shard artifacts
  (<dir>/docker-shard-<k>/docker-acceptance.xml, found recursively; a testcase's file from its
  `file` attribute, else its `classname`) and prints JSON: per file the sum of its testcase times
  (rounded to 0.1), seconds_per_case = total seconds / total cases.
ci.yml: the comment above the docker pytest step names the 33-minute limit.

The committed table need not cover every docker exam file: new labs fall back to counts. It may
also name a file that was since renamed or removed (the entry is then unused), so the existence
check allows a small stale share instead of failing an exam-only change that renames an exam file.
No Docker, no network, only fake data.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
MANAGER = REPO_ROOT / "labs" / "manager"
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
SCRIPTS_CI = REPO_ROOT / "scripts" / "ci"
PLUGIN = SCRIPTS_CI / "docker_shard.py"
TABLE = SCRIPTS_CI / "docker_shard_times.json"
REBUILD = SCRIPTS_CI / "docker_shard_times.py"

FAKE_FILES = {  # path under the fake rootdir -> docker cases
    "tests/acceptance/test_a.py": 5,
    "tests/acceptance/test_b.py": 3,
    "tests/acceptance/test_c.py": 3,
    "tests/acceptance/test_d.py": 2,
    "tests/acceptance/sub/test_e.py": 1,
}
A, B, C, D = (f"tests/acceptance/test_{x}.py" for x in "abcd")
E = "tests/acceptance/sub/test_e.py"

# Table 1: the 2-case d is slow, the 5-case a is fast. per_case 4 gives b 12, c 12, e 4 (absent).
# Weights d100 b12 c12 a10 e4; order d, b, c, a, e (b before c by path).
#   2 shards: d->1, b->2 (12), c->2 (24), a->2 (34), e->2 (38)
#   4 shards: d->1, b->2, c->3, a->4 (10), e->4 (10 is the least of 100,12,12,10)
#   8 shards: d->1, b->2, c->3, a->4, e->5
TABLE_1 = {"seconds_per_case": 4, "files": {D: 100, A: 10}}
PACKED_T1 = {
    2: {D: 1, B: 2, C: 2, A: 2, E: 2},
    4: {D: 1, B: 2, C: 3, A: 4, E: 4},
    8: {D: 1, B: 2, C: 3, A: 4, E: 5},
}
# Table 2: only a is listed (30 s), per_case 10 gives b 30, c 30, d 20, e 10.
# Order a30 b30 c30 d20 e10. 2 shards: a->1, b->2, c->1 (tie to lowest, 60), d->2 (50), e->2 (60)
TABLE_2 = {"seconds_per_case": 10, "files": {A: 30}}
PACKED_T2_2 = {A: 1, B: 2, C: 1, D: 2, E: 2}
COUNTS = dict(FAKE_FILES)


def _module(docker: int) -> str:
    return ("import pytest\n\n@pytest.mark.docker\n"
            f"@pytest.mark.parametrize('i', range({docker}))\n"
            "def test_d(i):\n    assert True\n")


@pytest.fixture(scope="module")
def fake_root(tmp_path_factory) -> Path:
    root = tmp_path_factory.mktemp("fake_exam_774")
    (root / "pytest.ini").write_text("[pytest]\nmarkers =\n    docker: needs docker\n")
    for rel, n in FAKE_FILES.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(_module(n))
    return root


def _write(path: Path, data) -> Path:
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def _run_pytest(root: Path, *args: str, shard: str | None = None, times: str | None = None,
                manifest: Path | None = None, hashseed: str = "0", scripts: Path = SCRIPTS_CI):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("LF_DOCKER_") and k != "PYTEST_ADDOPTS"}
    env["PYTHONPATH"] = str(scripts)
    env["PYTHONHASHSEED"] = hashseed
    if shard is not None:
        env["LF_DOCKER_SHARD"] = shard
    if times is not None:
        env["LF_DOCKER_SHARD_TIMES"] = times
    if manifest is not None:
        env["LF_DOCKER_SHARD_MANIFEST"] = str(manifest)
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(root),
           "-o", "addopts=", "-p", "docker_shard", *args]
    return subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=120)


def _ids(res) -> list[str]:
    return sorted(ln.strip() for ln in res.stdout.splitlines() if "::" in ln)


def _collect(root: Path, k: int, n: int, times: Path | None, **kw) -> list[str]:
    res = _run_pytest(root, "--collect-only", "-m", "docker", "tests", shard=f"{k}/{n}",
                      times=None if times is None else str(times), **kw)
    assert res.returncode in (0, 5), res.stdout + res.stderr
    return _ids(res)


def _owners(root: Path, n: int, times: Path | None, **kw) -> dict[str, int]:
    got: dict[str, int] = {}
    for k in range(1, n + 1):
        for i in _collect(root, k, n, times, **kw):
            got[i.split("::")[0]] = k
    return got


def _expected_ids() -> list[str]:
    return sorted(f"{rel}::test_d[{i}]" for rel, n in FAKE_FILES.items() for i in range(n))


def _plugin_module():
    assert PLUGIN.is_file(), "scripts/ci/docker_shard.py is missing"
    spec = importlib.util.spec_from_file_location("docker_shard_under_test", PLUGIN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------- partition()


@pytest.mark.parametrize("n", [2, 4, 8])
def test_partition_puts_a_slow_two_case_file_before_a_fast_five_case_file(n):
    got = _plugin_module().partition(
        dict(COUNTS), n, TABLE_1["files"], TABLE_1["seconds_per_case"])
    assert got == PACKED_T1[n], f"{n} shards: {got}"


def test_partition_mixes_table_files_with_count_times_per_case_for_absent_files():
    got = _plugin_module().partition(
        dict(COUNTS), 2, TABLE_2["files"], TABLE_2["seconds_per_case"])
    assert got == PACKED_T2_2, got


@pytest.mark.parametrize("n", [2, 4, 8])
def test_partition_without_a_table_or_without_per_case_is_plain_counts(n):
    mod = _plugin_module()
    plain = mod.partition(dict(COUNTS), n)
    assert mod.partition(dict(COUNTS), n, None, None) == plain
    assert mod.partition(dict(COUNTS), n, TABLE_1["files"], None) == plain
    assert mod.partition(dict(COUNTS), n, None, 4) == plain
    if n == 8:
        assert plain == {A: 1, B: 2, C: 3, D: 4, E: 5}


def test_partition_with_an_empty_table_packs_as_counts():
    mod = _plugin_module()
    assert mod.partition(dict(COUNTS), 4, {}, 7) == mod.partition(dict(COUNTS), 4)


# ---------------------------------------------------------------------------- plugin, table


@pytest.mark.parametrize("n", [2, 4, 8])
def test_a_table_named_by_the_variable_changes_the_packing(fake_root, tmp_path, n):
    table = _write(tmp_path / "t1.json", TABLE_1)
    assert _owners(fake_root, n, table) == PACKED_T1[n]


@pytest.mark.parametrize("n", [2, 4, 8])
def test_with_the_variable_unset_the_table_beside_the_plugin_is_the_default(
        fake_root, tmp_path, n):
    # ci.yml does not set LF_DOCKER_SHARD_TIMES: the committed table beside the plugin does the work
    beside = tmp_path / "plugin"
    beside.mkdir()
    (beside / "docker_shard.py").write_text(PLUGIN.read_text(encoding="utf-8"), encoding="utf-8")
    _write(beside / "docker_shard_times.json", TABLE_1)
    assert _owners(fake_root, n, None, scripts=beside) == PACKED_T1[n]


def test_files_absent_from_the_table_are_weighed_by_count_times_seconds_per_case(
        fake_root, tmp_path):
    table = _write(tmp_path / "t2.json", TABLE_2)
    assert _owners(fake_root, 2, table) == PACKED_T2_2


@pytest.mark.parametrize("n", [2, 4, 8])
def test_with_a_table_the_union_of_the_shards_is_every_docker_case_exactly_once(
        fake_root, tmp_path, n):
    table = _write(tmp_path / "t1.json", TABLE_1)
    seen: list[str] = []
    owner: dict[str, int] = {}
    for k in range(1, n + 1):
        ids = _collect(fake_root, k, n, table)
        seen += ids
        for f in {i.split("::")[0] for i in ids}:
            assert f not in owner, f"{f} is in shards {owner[f]} and {k}"
            owner[f] = k
    assert sorted(seen) == _expected_ids()


def test_the_manifest_with_a_table_lists_every_file_with_its_shard_and_keeps_its_keys(
        fake_root, tmp_path):
    table = _write(tmp_path / "t1.json", TABLE_1)
    for k in (1, 3, 8):
        target = tmp_path / f"m{k}.json"
        _collect(fake_root, k, 8, table, manifest=target)
        data = json.loads(target.read_text(encoding="utf-8"))
        assert {"shard", "shards", "files"} <= set(data)
        assert data["shard"] == k and data["shards"] == 8
        assert data["files"] == PACKED_T1[8]


def test_the_partition_with_a_table_is_deterministic_across_hash_seeds(fake_root, tmp_path):
    table = _write(tmp_path / "t1.json", TABLE_1)
    runs = [{k: _collect(fake_root, k, 8, table, hashseed=s) for k in range(1, 9)}
            for s in ("0", "1", "2")]
    assert runs[0] == runs[1] == runs[2]
    assert any(runs[0].values())


def test_the_tests_run_and_pass_on_the_shard_a_table_assigns(fake_root, tmp_path):
    table = _write(tmp_path / "t1.json", TABLE_1)
    res = _run_pytest(fake_root, "-m", "docker", "tests", shard="1/8", times=str(table))
    out = res.stdout + res.stderr
    assert res.returncode == 0, out
    assert re.search(r"\b2 passed, 12 deselected\b", out), out  # shard 1 is test_d.py: 2 of 14


@pytest.mark.parametrize("case", ["missing", "empty", "not-json", "truncated", "directory"])
def test_a_missing_or_malformed_table_file_fails_pytest_and_names_the_variable(
        fake_root, tmp_path, case):
    if case == "missing":
        target = tmp_path / "does-not-exist.json"
    elif case == "directory":
        target = tmp_path / "adir"
        target.mkdir()
    else:
        text = {"empty": "", "not-json": "this is not json at all",
                "truncated": '{"seconds_per_case": 4, "files": {"tests/acceptance/'}[case]
        target = _write(tmp_path / f"{case}.json", text)
    res = _run_pytest(fake_root, "-m", "docker", "tests", shard="1/8", times=str(target))
    out = res.stdout + res.stderr
    assert res.returncode != 0, f"{case} was accepted:\n{out}"
    assert "LF_DOCKER_SHARD_TIMES" in out, out
    assert "passed" not in out, f"tests ran with a bad table ({case}):\n{out}"


def test_the_committed_table_names_none_of_the_fake_files_so_count_packing_is_unchanged():
    data = json.loads(TABLE.read_text(encoding="utf-8"))
    assert not set(data["files"]) & set(FAKE_FILES), "a fake file of the #727 exam is in the table"


# ---------------------------------------------------------------------------- rebuild script


def _case(cls: str, name: str, seconds: float, file: str | None = None) -> str:
    attrs = f'classname="{cls}" name="{name}" time="{seconds}"'
    if file:
        attrs += f' file="{file}"'
    return f"<testcase {attrs}></testcase>"


def _report(cases: list[str]) -> str:
    return ('<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest" '
            f'errors="0" failures="0" skipped="0" tests="{len(cases)}" time="1.0">'
            f'{"".join(cases)}</testsuite></testsuites>')


def _fabricate(root: Path) -> Path:
    """Two shards, nested one folder deep. a: 3.26 s (2 cases, classname), b: 10.0 s (1 case,
    classname with a class suffix), e: 0.8 s (2 cases, the `file` attribute names it), c: 20.0 s
    (3 cases, shard 2). Eight cases, 34.06 s in all."""
    tree = root / "wrapper" / "artifacts"
    one = [_case("tests.acceptance.test_a", "test_x[0]", 1.26),
           _case("tests.acceptance.test_a", "test_x[1]", 2.0),
           _case("tests.acceptance.test_b.TestX", "test_y", 10.0),
           _case("elsewhere.unrelated.test_other", "test_z[0]", 0.5, file=E),
           _case("elsewhere.unrelated.test_other", "test_z[1]", 0.3, file=E)]
    two = [_case("tests.acceptance.test_c", f"test_w[{i}]", s)
           for i, s in enumerate((5.0, 7.0, 8.0))]
    for k, cases in ((1, one), (2, two)):
        d = tree / f"docker-shard-{k}"
        d.mkdir(parents=True)
        (d / "docker-acceptance.xml").write_text(_report(cases), encoding="utf-8")
        (d / "docker-shard-manifest.json").write_text("{}", encoding="utf-8")
    return tree


def _rebuild(tree: Path):
    return subprocess.run([sys.executable, "-I", str(REBUILD), str(tree)], capture_output=True,
                          text=True, timeout=60)


def test_the_rebuild_script_exists():
    assert REBUILD.is_file(), "scripts/ci/docker_shard_times.py is missing"


def test_the_rebuild_script_sums_testcase_seconds_per_file_and_averages_per_case(tmp_path):
    res = _rebuild(_fabricate(tmp_path))
    assert res.returncode == 0, res.stdout + res.stderr
    data = json.loads(res.stdout)
    assert set(data["files"]) == {A, B, C, E}, data["files"]
    want = {A: 3.3, B: 10.0, C: 20.0, E: 0.8}
    for path, seconds in want.items():
        assert data["files"][path] == pytest.approx(seconds, abs=0.051), (path, data["files"])
        assert round(data["files"][path], 1) == data["files"][path], "round to 0.1"
    assert data["seconds_per_case"] == pytest.approx(34.06 / 8, abs=0.06)


def test_the_rebuild_script_finds_the_shard_folders_however_deep_they_are_nested(tmp_path):
    tree = _fabricate(tmp_path)
    assert tree.parent.parent == tmp_path  # wrapper/artifacts/docker-shard-<k>: three levels down
    res = _rebuild(tmp_path)
    assert res.returncode == 0, res.stdout + res.stderr
    assert set(json.loads(res.stdout)["files"]) == {A, B, C, E}


def test_the_rebuild_script_reads_the_file_attribute_before_the_classname(tmp_path):
    data = json.loads(_rebuild(_fabricate(tmp_path)).stdout)
    assert "elsewhere/unrelated/test_other.py" not in data["files"]
    assert E in data["files"]


def test_the_rebuilt_table_drives_the_plugin(fake_root, tmp_path):
    table = _write(tmp_path / "rebuilt.json", _rebuild(_fabricate(tmp_path)).stdout)
    # weights c20 b10 d8.5 (absent, 2 x 4.26) a3.3 e0.8: by count the packing would differ
    assert _owners(fake_root, 4, table) == {C: 1, B: 2, D: 3, A: 4, E: 4}


# ---------------------------------------------------------------------------- committed table


def _committed() -> dict:
    assert TABLE.is_file(), "scripts/ci/docker_shard_times.json is missing"
    return json.loads(TABLE.read_text(encoding="utf-8"))


def test_the_committed_table_parses_with_a_positive_seconds_per_case():
    data = _committed()
    assert set(data) >= {"seconds_per_case", "files"}
    spc = data["seconds_per_case"]
    assert isinstance(spc, (int, float)) and not isinstance(spc, bool) and spc > 0, spc
    assert isinstance(data["files"], dict) and data["files"], "the table names no file"


def test_the_committed_table_names_only_existing_exam_files_with_positive_seconds():
    files = _committed()["files"]
    missing = [p for p in files if not (MANAGER / p).is_file()]
    assert len(missing) <= len(files) // 10, f"{len(missing)} of {len(files)} are gone: {missing}"
    for path, seconds in files.items():
        assert path.startswith("tests/acceptance/") and path.endswith(".py"), path
        assert "\\" not in path and ".." not in path, path
        assert isinstance(seconds, (int, float)) and not isinstance(seconds, bool), path
        assert seconds > 0, path


def _docker_budget_seconds() -> int:
    jobs = yaml.safe_load(CI.read_text(encoding="utf-8"))["jobs"]
    runs = [s["run"] for s in jobs["docker"]["steps"]
            if "tests/acceptance" in (s.get("run") or "") and "-m docker" in s["run"]]
    assert len(runs) == 1
    line = next(ln for ln in runs[0].splitlines()
                if "pytest" in ln and not ln.lstrip().startswith("#"))
    m = re.search(r"\btimeout\b.*?\s(\d+)m\b", line[:line.index("pytest")])
    assert m, f"no `timeout ... <n>m` in front of pytest: {line}"
    return int(m.group(1)) * 60


def test_with_the_committed_table_no_shard_of_eight_outruns_the_ci_yml_timeout():
    files = _committed()["files"]
    owner = _plugin_module().partition({p: 1 for p in files}, 8, files, 1)
    load = [0.0] * 8
    for path, shard in owner.items():
        load[shard - 1] += files[path]
    assert set(owner) == set(files)
    budget = _docker_budget_seconds()
    assert max(load) < budget, f"heaviest of 8 would run {max(load):.0f} s of {budget}: {load}"


# ---------------------------------------------------------------------------- ci.yml comment


def test_the_comment_above_the_docker_pytest_step_names_the_job_limit():
    jobs = yaml.safe_load(CI.read_text(encoding="utf-8"))["jobs"]
    job = jobs["docker"]
    limit = int(job["timeout-minutes"])
    steps = [s for s in job["steps"] if "tests/acceptance" in (s.get("run") or "")
             and "-m docker" in (s.get("run") or "")]
    assert len(steps) == 1
    comments = " ".join(ln.strip() for ln in steps[0]["run"].splitlines()
                        if ln.strip().startswith("#"))
    assert re.search(rf"\b{limit}[- ]minute", comments), comments
    assert "60-minute" not in comments, "the comment still names the old 60-minute limit"
