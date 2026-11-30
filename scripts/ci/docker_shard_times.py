"""Rebuild the docker shard time table (#774, D223) from downloaded shard artifacts.

Usage: python docker_shard_times.py <dir>
Reads every <dir>/**/docker-shard-<k>/docker-acceptance.xml and prints
{"seconds_per_case": s, "files": {path: seconds}} (sorted keys, seconds rounded to 0.1), where a
file's seconds are the sum of its testcase times in one report, the largest over the reports, and
seconds_per_case is the total of those seconds / the total of their cases.
"""
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from docker_shards_gate import _file_of


def build(root: Path) -> dict:
    best: dict[str, tuple[float, int]] = {}  # file -> (seconds, cases) of its longest report
    for report in sorted(root.rglob("docker-shard-*/docker-acceptance.xml")):
        seconds: dict[str, float] = defaultdict(float)
        cases: dict[str, int] = defaultdict(int)
        for case in ET.parse(report).getroot().iter("testcase"):
            f = _file_of(case, set())
            seconds[f] += float(case.get("time") or 0)
            cases[f] += 1
        for f, s in seconds.items():
            if f not in best or s > best[f][0]:
                best[f] = (s, cases[f])
    total = sum(s for s, _ in best.values())
    count = sum(c for _, c in best.values())
    return {
        "seconds_per_case": round(total / count, 1) if count else 0,
        "files": {f: round(best[f][0], 1) for f in sorted(best)},
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: docker_shard_times.py <dir>")
    print(json.dumps(build(Path(sys.argv[1])), indent=1, sort_keys=True))
