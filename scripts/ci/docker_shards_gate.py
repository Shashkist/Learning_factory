"""Gate over the sharded docker exam (#727, D202).

Usage: python docker_shards_gate.py <dir> [--budget-seconds N] [--headroom-percent P]

Below <dir>, each shard has a folder holding docker-acceptance.xml (JUnit) and
docker-shard-manifest.json (written by docker_shard.py). Exit 0 only when exactly the announced
number of shards is present, no shard took more than N * (100 - P) / 100 seconds (defaults 2400
and 25, so 1800; #815), the manifests agree, every report passes junit_gate.py, the files
seen in each report are the files its manifest gives that shard, and no file is in two shards.
"""
import argparse
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import junit_gate

REPORT = "docker-acceptance.xml"
MANIFEST = "docker-shard-manifest.json"


def _file_of(case, known: set[str]) -> str:
    if case.get("file"):
        return case.get("file").replace("\\", "/")
    parts = case.get("classname", "").split(".")
    for i in range(len(parts), 0, -1):  # longest prefix that is a known file
        if "/".join(parts[:i]) + ".py" in known:
            return "/".join(parts[:i]) + ".py"
    while len(parts) > 1 and parts[-1][:1].isupper():  # trailing class names
        parts.pop()
    return "/".join(parts) + ".py"


def _seconds(report: Path) -> tuple[str, float]:
    """The time of a shard: the root testsuite, or the sum of the testsuites of a wrapper."""
    root = ET.parse(report).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    raws = [s.get("time") for s in suites]
    if not suites:
        raise ValueError("no testsuite element, so no time")
    vals = []
    for raw in raws:
        try:
            v = float((raw or "").strip())
        except ValueError:
            raise ValueError(f"time is missing or not a number ({raw!r})") from None
        if not math.isfinite(v) or v < 0:
            raise ValueError(f"time is not a usable number ({raw!r})")
        vals.append(v)
    return (raws[0].strip() if len(raws) == 1 else f"{sum(vals):g}"), sum(vals)


def check(root: Path, budget: float = 2400, headroom: float = 25) -> list[str]:
    limit = budget * (100 - headroom) / 100
    errors: list[str] = []
    dirs = {p.parent for p in root.rglob(REPORT)} | {p.parent for p in root.rglob(MANIFEST)}
    shards: dict[int, Path] = {}
    manifests: dict[Path, dict] = {}
    for d in sorted(dirs):
        name = d.name
        if not (d / REPORT).is_file():
            errors.append(f"{name}: {REPORT} is missing")
        if not (d / MANIFEST).is_file():
            errors.append(f"{name}: {MANIFEST} is missing")
            continue
        try:
            data = json.loads((d / MANIFEST).read_text(encoding="utf-8"))
            k = data["shard"]
            manifests[d] = data
            if k in shards:
                errors.append(f"shard {k} is present twice ({shards[k].name}, {name})")
            shards[k] = d
        except (ValueError, KeyError, TypeError) as e:
            errors.append(f"{name}: unreadable manifest ({e!r})")
    counts = {m.get("shards") for m in manifests.values()}
    files = {json.dumps(m.get("files"), sort_keys=True) for m in manifests.values()}
    if len(counts) > 1:
        errors.append(f"manifests disagree on the shard count: {sorted(map(str, counts))}")
    if len(files) > 1:
        errors.append("manifests disagree on the files of the shards")
    n = next(iter(counts)) if len(counts) == 1 else None
    if n is not None and set(shards) != set(range(1, n + 1)):
        errors.append(f"want shards 1..{n}, found {sorted(shards)}")
    if not manifests:
        errors.append("no shard found: no manifest")
    seen_in: dict[str, int] = {}
    for k, d in sorted(shards.items()):
        if not (d / REPORT).is_file():
            continue
        errors += [f"shard {k}: {e}" for e in junit_gate.check(str(d / REPORT))]
        try:
            shown, secs = _seconds(d / REPORT)
            if secs > limit:
                errors.append(
                    f"shard {k} took {shown} s, over its limit of {limit:g} s "
                    f"({100 - headroom:g} % of the {budget:g} s budget): repack the shards "
                    "(refresh scripts/ci/docker_shard_times.json with docker_shard_times.py) "
                    "or add a shard")
        except (ET.ParseError, ValueError) as e:
            errors.append(f"shard {k}: cannot read the time of the report: {e}")
        assigned = manifests[d].get("files", {})
        known = set(assigned)
        seen = {_file_of(c, known) for c in ET.parse(d / REPORT).getroot().iter("testcase")}
        mine = {f for f, s in assigned.items() if s == k}
        for f in sorted(seen - mine):
            errors.append(f"shard {k} ran {f}, which its manifest does not assign to it")
        for f in sorted(mine - seen):
            errors.append(f"shard {k} did not run {f}, which its manifest assigns to it")
        for f in sorted(seen):
            if f in seen_in and seen_in[f] != k:
                errors.append(f"{f} ran in shards {seen_in[f]} and {k}")
            seen_in.setdefault(f, k)
    return errors


def _positive(text: str) -> float:
    v = float(text)
    if not math.isfinite(v) or v <= 0:
        raise argparse.ArgumentTypeError(f"want a number above 0, got {text!r}")
    return v


def _percent(text: str) -> float:
    v = float(text)
    if not math.isfinite(v) or not 0 <= v < 100:
        raise argparse.ArgumentTypeError(f"want a number from 0 up to 100, got {text!r}")
    return v


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--budget-seconds", type=_positive, default=2400)
    ap.add_argument("--headroom-percent", type=_percent, default=25)
    a = ap.parse_args()
    problems = check(Path(a.dir), a.budget_seconds, a.headroom_percent)
    for p in problems:
        print(f"FAIL: {p}")
    sys.exit(1 if problems else 0)
