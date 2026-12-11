"""Acceptance tests for issue #865 (on D223, D226, lesson L6): the committed docker shard time
table is refreshed, so the packed shards keep their headroom under the 1800 s PR limit.

Measured before writing (main CI runs 48262790796 and 48253010967, 8 docker shard artifacts each,
table rebuilt with scripts/ci/docker_shard_times.py, 53 files, files that exist today):
  committed table, packed in 8:   slowest shard 1421 s (and it lacks the Java and Flask files, which
                                  pack at count x 4.8 s, so the real slowest was 1612 s in #861)
  rebuilt from 48262790796, in 8: slowest shard 1259 s (average 1244 s), 25 % under 1800 s is 1350 s
  rebuilt from 48253010967, in 8: slowest shard 1150 s
The refresh alone reaches 25 % headroom with the eight shards ci.yml and the older exams (#727,
#774, #815) pin, so no shard is added and 1350 s is pinned. The packing here weighs the table's
own files (count 1, as the #774 exam does): a docker exam file absent from the table is weighed by
count x seconds-per-case by design, so no case demands an entry for every file. No Docker, no
network.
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
LIMIT = 1800  # 75 % of the 2400 s budget, the shard gate's limit
CEILING = LIMIT * 0.75  # 25 % headroom under the limit: 1350 s
JAVA = "tests/acceptance/test_issue_835_java_lab_image.py"
FLASK = "tests/acceptance/test_issue_693_flask_1_lab.py"


def _files() -> dict:
    assert TABLE.is_file(), "scripts/ci/docker_shard_times.json is missing"
    return json.loads(TABLE.read_text(encoding="utf-8"))["files"]


def _shards_in_ci_yml() -> int:
    job = yaml.safe_load(CI.read_text(encoding="utf-8"))["jobs"]["docker"]
    return len(job["strategy"]["matrix"]["shard"])


def _slowest_shard(files: dict, shards: int) -> float:
    spec = importlib.util.spec_from_file_location(
        "docker_shard_865", SCRIPTS_CI / "docker_shard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    live = {p: s for p, s in files.items() if (MANAGER / p).is_file()}  # renamed files are unused
    owner = mod.partition({p: 1 for p in live}, shards, live, 1)
    load = [0.0] * shards
    for path, k in owner.items():
        load[k - 1] += live[path]
    return max(load)


@pytest.mark.parametrize("name", [JAVA, FLASK])
def test_the_committed_table_has_a_positive_time_for_the_java_and_flask_files(name):
    files = _files()
    assert name in files, f"{name} has no entry: it packs at count x seconds-per-case"
    seconds = files[name]
    assert isinstance(seconds, (int, float)) and not isinstance(seconds, bool), seconds
    assert seconds > 0, seconds
    assert (MANAGER / name).is_file(), f"{name} does not exist"


def test_the_docker_job_still_runs_eight_or_ten_shards():
    assert _shards_in_ci_yml() in (8, 10)


def test_the_packed_slowest_shard_has_25_percent_headroom_under_the_1800_s_limit():
    shards = _shards_in_ci_yml()
    slowest = _slowest_shard(_files(), shards)
    assert slowest <= CEILING, (
        f"slowest of {shards} shards is {slowest:.0f} s, over {CEILING:.0f} s "
        f"(25 % under the {LIMIT} s limit): refresh the table from a recent main run")


def test_the_ci_yml_timeout_and_gate_budget_still_give_the_1800_s_limit():
    text = CI.read_text(encoding="utf-8")
    assert re.search(r"timeout -s INT -k 60 40m ", text)
    assert re.search(r"docker_shards_gate\.py docker-shards --budget-seconds 2400\b", text)
