"""Exam for issue #738: the repository drops its own factory skill and role agents.

Observable facts: the files are gone from the working tree, CLAUDE.md points a "continue the
factory" session at the plugin skill and plugin roles, the O29 item in OWNER.md names the
one-step way back, and nothing tracked in CI, deploy, scripts or the profile reads the files.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
CLAUDE_MD = REPO / "CLAUDE.md"
OWNER_MD = REPO / "docs" / "factory" / "OWNER.md"
ROLES = ("exam-writer", "implementer", "researcher", "reviewer")


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.?!])\s+|\n\s*\n", text) if s.strip()]


def _continue_paragraph() -> str:
    text = CLAUDE_MD.read_text(encoding="utf-8")
    paras = [p for p in re.split(r"\n\s*\n", text) if "continue the factory" in p]
    assert paras, 'CLAUDE.md has no paragraph about "continue the factory"'
    return paras[0]


def _o29_item() -> str:
    text = OWNER_MD.read_text(encoding="utf-8")
    m = re.search(r"^- \[[ x]\] \*\*O29\b.*?(?=^- \[[ x]\] \*\*O\d+|\Z)", text, re.S | re.M)
    assert m, "OWNER.md has no O29 item"
    return m.group(0)


def test_local_factory_skill_files_are_gone():
    skill_dir = REPO / ".claude" / "skills" / "factory"
    left = [p for p in skill_dir.rglob("*") if p.is_file()] if skill_dir.exists() else []
    assert not left, f"project skill files still exist: {left}"


@pytest.mark.parametrize("role", ROLES)
def test_local_role_agent_file_is_gone(role):
    assert not (REPO / ".claude" / "agents" / f"{role}.md").exists()


def test_claude_md_loads_the_plugin_skill_factory_factory():
    para = _continue_paragraph()
    hits = [
        s for s in _sentences(para)
        if "factory:factory" in s and re.search(r"\bload\b", s) and "skill" in s
    ]
    assert hits, "no sentence says to load the plugin skill `factory:factory`"


def test_claude_md_no_longer_loads_a_project_skill_named_factory():
    para = _continue_paragraph()
    assert not re.search(r"load the `factory` skill", para)
    assert not re.search(r"`factory` skill", para)
    assert not re.search(r"(?<![:\w-])`factory`(?![:\w-])", para)


@pytest.mark.parametrize("role", ROLES)
def test_claude_md_names_the_plugin_role(role):
    para = _continue_paragraph()
    assert f"factory:{role}" in para, f"CLAUDE.md paragraph lacks factory:{role}"


def test_owner_o29_names_git_revert_of_738_as_the_way_back():
    item = _o29_item()
    assert "#738" in item
    assert "git revert" in item
    assert "ends when #615" not in item


def _tracked(prefixes: tuple[str, ...]) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "--", *prefixes],
        cwd=REPO, capture_output=True, text=True, check=True,
    ).stdout
    return [line for line in out.splitlines() if line]


def test_nothing_in_ci_deploy_scripts_or_profile_reads_removed_files():
    pattern = re.compile(
        r"\.claude/skills/factory|\.claude/agents/(?:" + "|".join(ROLES) + r")\.md"
    )
    offenders = []
    for rel in _tracked((".github/", "labs/deploy/", "scripts/", ".factory/")):
        path = REPO / rel
        if not path.is_file() or rel.endswith("test_issue_738_drop_local_skill.py"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if pattern.search(line):
                offenders.append(f"{rel}:{n}")
    assert not offenders, f"removed files still referenced: {offenders}"
