"""Acceptance tests for issue #928 (D257): the docker exam runs in ten shards and the committed
shard time table is refreshed, so one slow case cannot push a shard over the 1800 s limit.

Run 48769017851 failed the aggregate: shard 4 took 2045 s because the java image build case took
623 s instead of 52-69 s. D257 settles the design: 10 shards, a table rebuilt from recent green
runs (it gains the java, maven-mirror and python-6 fixture files), the slowest packed shard at or
under 1350 s, and room for a 560 s single-case miss under the 1800 s limit. The 40m pytest timeout
and the 2400 s gate budget stay. No Docker, no network.
"""
import importlib.util
import json
import re
from pathlib import Path

import pytest
import yaml

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
MANAGER = REPO_ROOT / "labs" / "manager"
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
SCRIPTS_CI = REPO_ROOT / "scripts" / "ci"
TABLE = SCRIPTS_CI / "docker_shard_times.json"
SHARDS = 10
LIMIT = 1800
CEILING = 1350
MISS = 560  # the java image build miss of run 48769017851 (623 s against a usual 63 s)

# docker exam files absent from the table at 9e535a3b (D257: 60 files after, 53 before)
NEW_FILES = [
    "tests/acceptance/test_issue_836_java_checker.py",
    "tests/acceptance/test_issue_839_java_smoke.py",
    "tests/acceptance/test_issue_840_java_1_lab.py",
    "tests/acceptance/test_issue_841_java_2_lab.py",
    "tests/acceptance/test_issue_913_maven_seed_mirror.py",
    "tests/acceptance/test_issue_921_python_6_random_fixtures.py",
    "tests/acceptance/test_issue_921_review_round1_cases.py",
]


def _job() -> dict:
    return yaml.safe_load(CI.read_text(encoding="utf-8"))["jobs"]["docker"]


def _files() -> dict:
    assert TABLE.is_file(), "scripts/ci/docker_shard_times.json is missing"
    return json.loads(TABLE.read_text(encoding="utf-8"))["files"]


def _slowest_shard(files: dict, shards: int) -> float:
    spec = importlib.util.spec_from_file_location(
        "docker_shard_928", SCRIPTS_CI / "docker_shard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    live = {p: s for p, s in files.items() if (MANAGER / p).is_file()}
    owner = mod.partition({p: 1 for p in live}, shards, live, 1)
    load = [0.0] * shards
    for path, k in owner.items():
        load[k - 1] += live[path]
    return max(load)


def test_the_docker_matrix_is_exactly_shards_one_to_ten():
    matrix = _job()["strategy"]["matrix"]["shard"]
    assert sorted(matrix) == list(range(1, SHARDS + 1)), matrix


def test_lf_docker_shard_is_matrix_shard_over_ten():
    text = CI.read_text(encoding="utf-8")
    found = set(re.findall(r"LF_DOCKER_SHARD:\s*\$\{\{\s*matrix\.shard\s*\}\}/(\d+)\b", text))
    assert found == {str(SHARDS)}, found


@pytest.mark.parametrize("name", NEW_FILES)
def test_the_committed_table_has_a_positive_time_for_each_file_it_lacked(name):
    assert (MANAGER / name).is_file(), f"{name} does not exist"
    files = _files()
    assert name in files, f"{name} has no entry: it packs at count x seconds-per-case"
    seconds = files[name]
    assert isinstance(seconds, (int, float)) and not isinstance(seconds, bool), seconds
    assert seconds > 0, seconds


def test_ten_packed_shards_have_a_slowest_at_or_under_1350_s():
    slowest = _slowest_shard(_files(), SHARDS)
    assert slowest <= CEILING, f"slowest of {SHARDS} shards is {slowest:.0f} s, over {CEILING} s"


def test_the_slowest_packed_shard_absorbs_a_560_s_single_case_miss_under_the_limit():
    slowest = _slowest_shard(_files(), SHARDS)
    assert slowest + MISS < LIMIT, (
        f"slowest {slowest:.0f} s + {MISS} s miss = {slowest + MISS:.0f} s, over {LIMIT} s")


def test_the_40m_timeout_and_the_2400_s_gate_budget_stay():
    text = CI.read_text(encoding="utf-8")
    assert re.search(r"timeout -s INT -k 60 40m ", text)
    assert re.search(r"docker_shards_gate\.py docker-shards --budget-seconds 2400\b", text)
