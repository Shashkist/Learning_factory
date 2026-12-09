"""Exam for issue #868 (incident #867): the dashboard is built by the factory package at v0.4.0.

Every Factory dashboard run on main failed once a private repository (Shashkist/e-sign,
`visibility: private` in docs/factory/repos.yaml) was connected: the old pinned code called
`gh issue list -R Shashkist/e-sign` with the workflow token. The v0.4.0 code shows a private
repository without FACTORY_PRIVATE_READ_TOKEN as n/a and never calls gh for it (D239), so the
build job must stay secret-free and only the pin moves.

Reads .github/workflows/factory-dashboard.yml only (no network, no factory clone):

  * the Shashkist/factory checkout of the build job is at the v0.4.0 commit, and the same line
    names the tag in a comment;
  * no step of the build job references `secrets.` or sets FACTORY_PRIVATE_READ_TOKEN.

The #568 exams keep covering the rest of the pinned-build shape (own path, no write scope).
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[4]
WORKFLOW = REPO / ".github" / "workflows" / "factory-dashboard.yml"
FACTORY = "Shashkist/factory"
V040_SHA = "4f0a202ca66dd19a84acfc90d6a398add260cb7f"
SECRETS = re.compile(r"\bsecrets\b", re.IGNORECASE)
PRIVATE_TOKEN = "FACTORY_PRIVATE_READ_TOKEN"


def wf() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def snapshot_job() -> dict:
    found = [
        j for j in wf()["jobs"].values()
        if any(
            str(s.get("uses", "")).startswith("actions/checkout")
            and (s.get("with") or {}).get("repository") == FACTORY
            for s in j.get("steps", [])
        )
    ]
    assert len(found) == 1, "expected exactly one job that checks out Shashkist/factory"
    return found[0]


def factory_checkout_step() -> dict:
    return next(
        s for s in snapshot_job()["steps"]
        if (s.get("with") or {}).get("repository") == FACTORY
    )


def test_factory_checkout_ref_is_the_v040_commit():
    ref = str((factory_checkout_step().get("with") or {}).get("ref", ""))
    assert ref == V040_SHA, f"the factory pin must be the v0.4.0 commit, got {ref!r}"


def test_the_ref_line_names_the_v040_tag_in_a_comment():
    lines = [
        ln for ln in WORKFLOW.read_text(encoding="utf-8").splitlines()
        if re.match(r"\s*ref:\s*" + V040_SHA + r"(\s|$)", ln)
    ]
    assert len(lines) == 1, "expected exactly one `ref:` line carrying the v0.4.0 commit"
    assert re.search(r"\s#.*\bv0\.4\.0\b", lines[0]), f"no v0.4.0 comment on {lines[0]!r}"


def test_the_snapshot_job_references_no_secrets():
    job_text = yaml.safe_dump(snapshot_job())
    assert not SECRETS.search(job_text), "the build job must stay secret-free (D239)"
    top = {k: v for k, v in wf().items() if k != "jobs"}
    assert not SECRETS.search(yaml.safe_dump(top)), "no workflow-level secrets reach the build job"


def test_the_private_read_token_is_not_set_for_the_snapshot_job():
    # D239: private repositories show n/a; the token stays out of the pinned build job.
    assert PRIVATE_TOKEN not in yaml.safe_dump(snapshot_job())
    top = {k: v for k, v in wf().items() if k != "jobs"}
    assert PRIVATE_TOKEN not in yaml.safe_dump(top)
