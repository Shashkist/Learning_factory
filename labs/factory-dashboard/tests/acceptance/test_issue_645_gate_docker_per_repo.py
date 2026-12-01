"""Exam for #645 (D160 amendment, D176): the shipped repos.yaml and the docker job.

The gate cases of this exam went with scripts/merge_gate.py (D208): `factory-tools merge-gate`
is examined in Shashkist/factory. What stays is the check of the shipped docs/factory/repos.yaml.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

LF = "Shashkist/Learning_factory"
FACTORY = "Shashkist/factory"


# the shipped repos.yaml

def _entries():
    entries, cur = {}, None
    text = (ROOT / "docs" / "factory" / "repos.yaml").read_text(encoding="utf-8-sig")
    for raw in text.splitlines():
        line = raw.split(" #", 1)[0].rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("- "):
            cur = {}
            line = "  " + line[2:]
        key, _, value = line.strip().partition(":")
        cur[key] = value.strip().strip("'\"")
        if key == "repo":
            entries[cur["repo"]] = cur
    return entries


def test_shipped_repos_yaml_says_factory_has_no_docker_job():
    assert _entries()[FACTORY].get("docker_check", "").lower() == "false"


def test_shipped_repos_yaml_says_learning_factory_has_the_docker_job():
    assert _entries()[LF].get("docker_check", "").lower() == "true"
