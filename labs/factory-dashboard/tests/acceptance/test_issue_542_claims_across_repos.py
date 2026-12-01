"""Exam for issue #542 (slice 1 of #536, D143): the repos file.

The claim cases of this exam went with scripts/issue_lock.py (D208): `factory-tools claim` is
examined in Shashkist/factory. What stays is the check of the shipped docs/factory/repos.yaml.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

HERE_REPO = "Shashkist/Learning_factory"
OTHER_REPO = "Shashkist/factory"


def test_repository_repos_yaml_lists_this_repository_as_default_and_the_factory_repository():
    import yaml

    path = ROOT / "docs" / "factory" / "repos.yaml"
    assert path.is_file(), "docs/factory/repos.yaml is missing"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    entries = data["repos"] if isinstance(data, dict) else data
    by_repo = {e["repo"]: e for e in entries}
    assert [e["repo"] for e in entries if e.get("default") is True] == [HERE_REPO]
    assert by_repo[HERE_REPO]["ship"] == "deploy-smoke"
    assert by_repo[OTHER_REPO]["ship"] == "main-ci"
    assert by_repo[OTHER_REPO]["clone"] == "C:\\projects\\factory"
    assert all(e.get("clone") for e in entries)
