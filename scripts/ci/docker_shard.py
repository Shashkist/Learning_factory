"""Pytest plugin: run one shard of the docker-marked exam (#727, D202, #774).

Load with `-p docker_shard` and PYTHONPATH holding scripts/ci. With LF_DOCKER_SHARD=k/n, after
`-m` selection only the items of whole test files assigned to shard k stay; the rest are reported
as deselected. Files are packed by weight (largest first, then path) onto the shard with the
least weight so far (ties to the lowest shard), so every shard computes the same partition.
The weight of a file is its measured seconds in the time table (D223), else its item count times
the table's seconds_per_case, else (no table) its item count. The table is LF_DOCKER_SHARD_TIMES=<file>
when set (a missing or malformed file is a usage error), else docker_shard_times.json beside this
plugin if present. LF_DOCKER_SHARD_MANIFEST=<file> gets {"shard", "shards", "files": {path: shard}}.
Unset LF_DOCKER_SHARD: no change. Any other malformed value stops pytest with a usage error.
"""
import json
import math
import os
import re
from collections import Counter
from pathlib import Path

import pytest

ENV = "LF_DOCKER_SHARD"
MANIFEST_ENV = "LF_DOCKER_SHARD_MANIFEST"
TIMES_ENV = "LF_DOCKER_SHARD_TIMES"
DEFAULT_TIMES = Path(__file__).with_name("docker_shard_times.json")


def parse(value: str) -> tuple[int, int]:
    m = re.fullmatch(r"([0-9]+)/([0-9]+)", value)
    if m and 1 <= int(m.group(1)) <= int(m.group(2)):
        return int(m.group(1)), int(m.group(2))
    raise pytest.UsageError(f"{ENV} must be <k>/<n> with 1 <= k <= n, got {value!r}")


def partition(counts: dict[str, int], shards: int, times=None, per_case=None) -> dict[str, int]:
    # integer weights (tenths of a second), so absent files pack exactly proportional to counts
    if times is None or per_case is None:
        weight = dict(counts)
    else:
        unit = max(1, round(per_case * 10))
        weight = {p: round(times[p] * 10) if p in times else counts[p] * unit for p in counts}
    load = [0] * shards
    owner = {}
    for path in sorted(counts, key=lambda p: (-weight[p], p)):
        k = load.index(min(load))
        load[k] += weight[path]
        owner[path] = k + 1
    return owner


def load_times() -> tuple[dict | None, float | None]:
    named = os.environ.get(TIMES_ENV)
    if named is None and not DEFAULT_TIMES.is_file():
        return None, None
    path = Path(named) if named is not None else DEFAULT_TIMES
    try:
        table = json.loads(path.read_text(encoding="utf-8"))
        files = {str(k): float(v) for k, v in table["files"].items()}
        per_case = float(table["seconds_per_case"])
        if not (math.isfinite(per_case) and per_case > 0):
            raise ValueError(f"seconds_per_case must be a positive number, got {per_case}")
        for name, seconds in files.items():
            if not (math.isfinite(seconds) and seconds >= 0):
                raise ValueError(f"time of {name} must be a non-negative number, got {seconds}")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise pytest.UsageError(f"{TIMES_ENV}: cannot use time table {str(path)!r}: {e}") from e
    return files, per_case


def pytest_configure(config):
    value = os.environ.get(ENV)
    if value is not None:
        parse(value)
        load_times()


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config, items):
    value = os.environ.get(ENV)
    if value is None:
        return
    shard, shards = parse(value)

    def rel(item) -> str:
        return item.path.relative_to(config.rootpath).as_posix()

    counts = dict(Counter(rel(i) for i in items))
    times, per_case = load_times()
    owner = partition(counts, shards, times, per_case)
    kept = [i for i in items if owner[rel(i)] == shard]
    dropped = [i for i in items if owner[rel(i)] != shard]
    if dropped:
        config.hook.pytest_deselected(items=dropped)
    items[:] = kept
    target = os.environ.get(MANIFEST_ENV)
    if target:
        with open(target, "w", encoding="utf-8") as f:
            json.dump({"shard": shard, "shards": shards, "files": owner}, f, sort_keys=True)
