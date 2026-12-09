"""Exam for #864: the `image-java` jshell result check accepts an echoed input line.

PR #862 (run 48087211494) failed on a good image: jshell printed the input and the result on
one line (`->  System.out.println(40 + 2) 42`), and the step's `grep -qE '(^|> *)42$'` only
accepts 42 on its own line or right after the prompt.

These are static cases (no Docker, they run in the `manager-exam` job). They parse
.github/workflows/ci.yml, find the step "Check the tools as student under production run flags"
of the job `image-java` by name, and EXECUTE the step's checks the way CI does: the lines of
the step's script that follow the `out=$(docker run ...)` assignment, in `bash -eo pipefail`,
with `out` set to a sample of what the container would print. Exit status 0 means the CI step
passes. Nothing here depends on how the checks are written, only on what they accept or reject.

Sample outputs always carry the java and javac version lines, so only the jshell result decides.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parent
REPO_ROOT = next(p for p in HERE.parents if (p / "labs").is_dir() and (p / ".github").is_dir())
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
JOB = "image-java"
STEP = "Check the tools as student under production run flags"

JAVA = 'openjdk version "21.0.5" 2024-10-15 LTS'
JAVAC = "javac 21.0.5"


def _step_script() -> str:
    doc = yaml.safe_load(CI.read_text(encoding="utf-8"))
    steps = doc["jobs"][JOB]["steps"]
    found = [s for s in steps if s.get("name") == STEP]
    assert len(found) == 1, f"step {STEP!r} not found exactly once in job {JOB}"
    return found[0]["run"]


def _checks_script() -> str:
    """The script lines after the `out=$(...)` assignment: echo and the greps."""
    lines = _step_script().splitlines()
    idx = next((i for i, ln in enumerate(lines) if re.match(r"\s*out=\$\(", ln)), None)
    assert idx is not None, "the step no longer captures the container output in `out`"
    rest = "\n".join(lines[idx + 1 :])
    assert "grep" in rest, "the step checks nothing after capturing the output"
    return rest


def _passes(jshell_part: str, java: str = JAVA, javac: str = JAVAC) -> bool:
    bash = shutil.which("bash")
    assert bash, "bash is required to run the CI step checks"
    out = "\n".join(x for x in (java, javac, jshell_part) if x is not None)
    env = {**os.environ, "OUT": out}
    script = 'out="$OUT"\n' + _checks_script()
    proc = subprocess.run(
        [bash, "-eo", "pipefail", "-c", script],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return proc.returncode == 0


# ------------------------------------------------------------ the step is still found and strict


def test_the_step_runs_in_the_image_java_job_and_keeps_its_version_checks():
    script = _step_script()
    assert 'version "21' in script, "the java 21 check is gone"
    assert re.search(r"\^javac 21", script), "the javac 21 check is gone"
    assert "jshell" in script


def test_sample_with_a_clean_result_line_passes_so_the_harness_is_sound():
    assert _passes("42")


def test_java_version_other_than_21_still_fails():
    assert not _passes("42", java='openjdk version "17.0.9" 2023-10-17')


def test_javac_version_other_than_21_still_fails():
    assert not _passes("42", javac="javac 17.0.9")


# ---------------------------------------------------- accept: 42 is the last token of a line


def test_accepts_42_after_an_echoed_input_on_the_same_line():
    # the failing run 48087211494, verbatim, with the trailing prompt line
    assert _passes("->  System.out.println(40 + 2) 42\n->")


def test_accepts_42_on_its_own_line():
    assert _passes("42")


def test_accepts_42_after_the_jshell_prompt():
    assert _passes("jshell> 42")


def test_accepts_42_after_the_arrow_prompt():
    assert _passes("-> 42")


def test_accepts_42_when_the_line_has_trailing_prompt_lines():
    assert _passes("jshell> 42\njshell>")


# ------------------------------------------------------------ reject: not 42, or 42 not last token


def test_fails_on_empty_jshell_output():
    assert not _passes("")


def test_fails_on_other_output_without_42():
    assert not _passes("|  Error:\n|  cannot find symbol")


@pytest.mark.parametrize(
    "sample",
    [
        "41",
        "jshell> 41",
        "-> 41",
        "->  System.out.println(40 + 2) 41\n->",
    ],
    ids=["own-line", "jshell-prompt", "arrow-prompt", "echoed-input"],
)
def test_mutation_the_expression_yields_41_fails(sample):
    assert not _passes(sample)


@pytest.mark.parametrize(
    "sample",
    [
        "142",
        "jshell> 142",
        "->  System.out.println(140 + 2) 142",
        "420",
        "jshell> 420",
        "->  System.out.println(400 + 20) 420",
    ],
    ids=["142", "142-prompt", "142-echoed", "420", "420-prompt", "420-echoed"],
)
def test_fails_when_42_is_only_part_of_a_longer_number(sample):
    assert not _passes(sample)


@pytest.mark.parametrize(
    "sample",
    ["42 is the answer", "jshell> 42 is the answer", "-> 42 apples\n->"],
)
def test_fails_when_42_is_not_the_last_token(sample):
    assert not _passes(sample)
