"""Acceptance tests for issue #881: a java lab is isolated exactly like a term lab.

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 6 (P4/P5), plan
docs/superpowers/plans/2026-12-07-java-course.md task 8 (the plan link is the manager's job).
The python-6 criterion of the issue moved to #921 (shipped in #923). No Docker: the labs come
from the real loader over labs/content (a java lab, java-1, and a term lab, bash-1) and the spec
from `app.runtime.container_spec`, a pure function.

CONTRACT: for the same session id, time limit and sudo flag, the whole create body of a java lab
equals that of a term lab (every key, nested) except HostConfig Memory, MemorySwap and NanoCpus
(and Image, which is the java image by definition). Those three are set, non-zero, and the
java values (Memory == MemorySwap == lab.memory_mb MiB, NanoCpus == lab.cpus * 1e9) differ from
the term ones (256 MiB, 0.5 CPU) in the defaults. Sudo is a lab property; the real java labs
have none, so the sudo variants are derived with dataclasses.replace(lab, sudo=True).

Mutation results (each mutant applied to app/runtime.py, this file run, then reverted):
  1. java NetworkMode "bridge"                  -> FAILED (all java cases)
  2. java extra NET_RAW capability              -> FAILED
  3. java PidsLimit -1                          -> FAILED
  4. java with sudo runs runc, not runsc-suid   -> FAILED (the sudo cases)
  5. java ReadonlyRootfs True (outside the 4)   -> FAILED
  6. java SecurityOpt [] without sudo           -> FAILED
The code is right today: on origin/main the file passes.
"""

import copy
import dataclasses
import uuid
from pathlib import Path

import pytest

from app.content import load_labs
from app.runtime import MB, container_spec

SID = str(uuid.UUID("00000000-0000-0000-0000-000000000881"))
CONTENT = Path(__file__).resolve().parents[3] / "content"
ALLOWED = ("Memory", "MemorySwap", "NanoCpus")
ENV = (
    "LF_LAB_JAVA_IMAGE",
    "LF_LAB_TERM_IMAGE",
    "LF_LAB_CODE_IMAGE",
    "LF_LAB_NETWORK",
    "LF_SUDO_RUNTIME",
)


@pytest.fixture(autouse=True)
def _fixed(monkeypatch):
    for name in ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("app.runtime.time.time", lambda: 1_800_000_000.0)


@pytest.fixture(scope="module")
def labs():
    result = load_labs(CONTENT)
    assert "java-1" in result.labs and result.labs["java-1"].image == "java"
    assert "bash-1" in result.labs and result.labs["bash-1"].image == "term"
    return result.labs["java-1"], result.labs["bash-1"]


def _pair(labs, sudo: bool, **java_extra):
    java, term = labs
    java = dataclasses.replace(java, sudo=sudo, **java_extra)
    term = dataclasses.replace(term, sudo=sudo, time_limit_min=java.time_limit_min)
    return java, term


def _specs(labs, sudo: bool, **java_extra):
    java, term = _pair(labs, sudo, **java_extra)
    return java, container_spec(java, SID), container_spec(term, SID)


def _without_allowed(spec):
    spec = copy.deepcopy(spec)
    for key in ALLOWED:
        spec["HostConfig"].pop(key)
    spec.pop("Image")
    return spec


VARIANTS = [
    pytest.param(False, {}, id="no-sudo-defaults"),
    pytest.param(True, {}, id="sudo-defaults"),
    pytest.param(False, {"memory_mb": 512, "cpus": 2}, id="no-sudo-max-limits"),
    pytest.param(True, {"memory_mb": 512, "cpus": 2}, id="sudo-max-limits"),
]


@pytest.mark.parametrize(("sudo", "extra"), VARIANTS)
def test_java_spec_equals_term_spec_apart_from_memory_and_cpu(labs, sudo, extra):
    _, jspec, tspec = _specs(labs, sudo, **extra)
    assert _without_allowed(jspec) == _without_allowed(tspec)


@pytest.mark.parametrize(("sudo", "extra"), VARIANTS)
def test_java_memory_and_cpu_are_set_with_the_java_values(labs, sudo, extra):
    java, jspec, tspec = _specs(labs, sudo, **extra)
    host, term_host = jspec["HostConfig"], tspec["HostConfig"]
    assert host["Memory"] == java.memory_mb * MB > 0
    assert host["MemorySwap"] == host["Memory"]
    assert host["NanoCpus"] == java.cpus * 1_000_000_000 > 0
    assert term_host["Memory"] == 256 * MB and term_host["NanoCpus"] == 500_000_000
    assert (host["Memory"], host["NanoCpus"]) != (term_host["Memory"], term_host["NanoCpus"])
    # the only HostConfig keys that may differ are the three allowed ones
    differing = {k for k in host.keys() | term_host.keys() if host.get(k) != term_host.get(k)}
    assert differing <= set(ALLOWED)


def test_java_isolation_fields_are_the_hardened_ones(labs):
    """Named guards on top of the whole-spec comparison, so a failure reads clearly."""
    _, jspec, _ = _specs(labs, False)
    host = jspec["HostConfig"]
    assert host["NetworkMode"] == "lf-labs"
    assert host["Runtime"] == "runsc"
    assert host["PidsLimit"] == 256
    assert host["CapDrop"] == ["ALL"] and host["CapAdd"] == ["SETUID", "SETGID"]
    assert host["SecurityOpt"] == ["no-new-privileges"]
    _, jsudo, _ = _specs(labs, True)
    assert jsudo["HostConfig"]["Runtime"] == "runsc-suid"
    assert "NET_RAW" not in jsudo["HostConfig"]["CapAdd"]
