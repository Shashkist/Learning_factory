"""Acceptance tests for issue #935 (D261): the docker job pulls the public Docker Hub images its
exams need in one step before the timed work, with bounded retries, so a Hub outage (incident
#934) is one line naming the image and not a failure deep in a shard. Non-docker: reads ci.yml
and the repo, and runs the step's script against a fake `docker`.

The steps are found by what they do, never by position or by "the first step that mentions X":
the pull step is the one step of the docker job running `docker pull` (exactly one must exist),
the timed work is every step that runs pytest or `docker build`. The image list is computed from
the Dockerfiles and the docker-marked test sources; an explicit minimum list is kept on top.
"""
import ast
import os
import re
import shutil
import subprocess
import warnings
from pathlib import Path

import pytest
import yaml

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
MANAGER = REPO_ROOT / "labs" / "manager"
DOCKERFILES = sorted(p for p in (REPO_ROOT / "labs").rglob("Dockerfile")
                     if "node_modules" not in p.parts)
# hello-world is pulled from mirror.gcr.io by bootstrap and run with --pull=never: not listed
MINIMUM = [
    "postgres:16",
    "postgres:16.4-alpine",
    "nginx:1.27.3-alpine",
    "curlimages/curl:8.10.1",
    "alpine:3.20",
    "alpine",
    "node:22.12-slim",
    "python:3.12-slim",
    "ubuntu:24.04",
]
STEP_MAX_MINUTES = 8
TRY_CAP_MAX_SECONDS = 120  # D261: each try is capped at 90 s
PULL = r"\bdocker(?:\s+image)?\s+pull\b"
UNITS = {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}
BOOLEAN_FLAGS = {"-d", "-i", "-t", "-it", "--rm", "--init", "--privileged", "--read-only"}
UNTAGGED = re.compile(r"^[a-z][a-z0-9._-]*(/[a-z0-9._-]+)*$")
IMAGE_SHAPE = re.compile(r"^[a-z][a-z0-9._-]*(/[a-z0-9._-]+)*:[A-Za-z0-9][A-Za-z0-9._-]*$")


def _norm(image: str) -> str:
    last = image.rsplit("/", 1)[-1]
    return image if ":" in last else image + ":latest"


def _job() -> dict:
    return yaml.safe_load(CI.read_text(encoding="utf-8"))["jobs"]["docker"]


def _steps() -> list[dict]:
    return _job()["steps"]


def _pull_step() -> tuple[int, dict]:
    found = [(i, s) for i, s in enumerate(_steps())
             if re.search(PULL, _code(s.get("run", "")))]
    assert len(found) == 1, f"the docker job needs exactly one `docker pull` step, has {len(found)}"
    return found[0]


def _code(script: str) -> str:
    return "\n".join(ln for ln in script.splitlines() if not ln.lstrip().startswith("#"))


def _script() -> str:
    return _pull_step()[1]["run"]


def _listed_images() -> list[str]:
    m = re.search(r'^\s*images="([^"]+)"', _script(), re.M)
    assert m, 'the pull step has no `images="..."` list'
    return m.group(1).split()


def _is_hub(ref: str) -> bool:
    first = ref.split("/", 1)[0]
    return not ("/" in ref and ("." in first or ":" in first or first == "localhost"))


def _dockerfile_bases() -> set[str]:
    bases: set[str] = set()
    assert len(DOCKERFILES) >= 3, f"expected the manager, term and java Dockerfiles: {DOCKERFILES}"
    for path in DOCKERFILES:
        refs, aliases = [], set()
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"(?i)^\s*FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?", line)
            if m:
                refs.append(m.group(1))
                if m.group(2):
                    aliases.add(m.group(2).lower())
        bases |= {_norm(r) for r in refs
                  if r.lower() not in aliases and _is_hub(r) and "$" not in r}
    return bases


def _docker_test_files() -> list[Path]:
    out = []
    for path in sorted((MANAGER / "tests").rglob("*.py")):
        if path.name == Path(__file__).name:
            continue
        text = path.read_text(encoding="utf-8")
        if re.search(r"pytest\.mark\.docker|pytestmark\s*=.*docker", text):
            out.append(path)
    return out


def _test_images() -> set[str]:
    """Image names that docker-marked tests pass to `docker run` / `docker pull`: string literals
    of image shape in a call or list that holds the word "run" or "pull" (and, there, the first
    untagged name after the flags), plus module-level image-shaped string constants (any name,
    annotated or not) and untagged module-level *_IMAGE constants."""
    found: set[str] = set()
    for path in _docker_test_files():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(
                    node.value, ast.Constant) and isinstance(node.value.value, str):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                names = [t.id for t in targets if isinstance(t, ast.Name)]
                value = node.value.value
                if IMAGE_SHAPE.match(value) or (
                        any(n.upper().endswith("IMAGE") for n in names) and UNTAGGED.match(value)):
                    found.add(value)
        for node in ast.walk(tree):
            args = []
            if isinstance(node, ast.Call):
                args = node.args
            elif isinstance(node, ast.List):
                args = node.elts
            strings = [a.value for a in args
                       if isinstance(a, ast.Constant) and isinstance(a.value, str)]
            if not {"run", "pull"} & set(strings):
                continue
            found |= {s for s in strings if IMAGE_SHAPE.match(s)}
            # untagged: the first plain word after run/pull that is not a flag or a flag's value;
            # a variable in that position is the image (a *_IMAGE constant covers it): stop there
            started = False
            takes_value = False
            for a in args:
                is_str = isinstance(a, ast.Constant) and isinstance(a.value, str)
                value = a.value if is_str else None
                if value in ("run", "pull"):
                    started = True
                elif not started or isinstance(a, ast.Starred):
                    continue
                elif value is not None and value.startswith("-"):
                    takes_value = "=" not in value and value not in BOOLEAN_FLAGS
                elif takes_value:
                    takes_value = False
                elif value is not None and UNTAGGED.match(value):
                    found.add(value)
                    break
                else:
                    break
    return {s for s in found if _is_hub(s) and not s.startswith("lf-") and s != "hello-world"}


def test_the_pull_step_runs_before_the_unit_tests_the_prebuild_and_the_timed_pytest_step():
    idx, _ = _pull_step()
    timed = [i for i, s in enumerate(_steps())
             if i != idx and re.search(r"\bpytest\b|\bdocker build\b", _code(s.get("run", "")))]
    assert len(timed) >= 3, "expected the unit-test, pre-build and exam steps to be found"
    assert idx < min(timed), f"pull step at {idx}, first timed step at {min(timed)}"


def test_the_pytest_exam_step_is_found_once_and_keeps_its_40_minute_bound():
    exams = [s for s in _steps()
             if re.search(r"pytest\s+tests/acceptance", _code(s.get("run", "")))]
    assert len(exams) == 1, f"{len(exams)} steps run the acceptance exam"
    assert re.search(r"\btimeout\b[^\n]*\b40m\b[^\n]*\bpytest\b", exams[0]["run"]), exams[0]["run"]


def test_the_pull_step_has_its_own_timeout_of_at_most_eight_minutes():
    value = _pull_step()[1].get("timeout-minutes")
    assert value is not None, "the pull step has no timeout-minutes"
    assert 1 <= int(value) <= STEP_MAX_MINUTES, value


def _pull_lines() -> list[str]:
    lines = [ln for ln in _code(_script()).splitlines() if re.search(PULL, ln)]
    assert lines, "no docker pull line"
    return lines


def test_each_pull_try_is_wrapped_in_timeout():
    for ln in _pull_lines():
        assert re.search(r"\btimeout\b[^|;&]*" + PULL, ln), ln


def test_the_pull_step_has_no_condition_and_does_not_continue_on_error():
    step = _pull_step()[1]
    assert "if" not in step, f"the pull step is conditional: {step['if']!r} (every shard must pull)"
    coe = step.get("continue-on-error", False)
    assert str(coe).strip().lower() in ("false", "0", "no", ""), (
        f"continue-on-error: {coe!r} lets a failed pull go on into the timed exam")


def _seconds(text: str) -> float:
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([smhd]?)", text)
    assert m, f"not a duration: {text!r}"
    return float(m.group(1)) * UNITS[m.group(2)]


LONG_OPTIONS = ["--foreground", "--help", "--kill-after", "--preserve-status", "--signal",
                "--verbose", "--version"]
LONG_ALLOWED = {"--foreground", "--kill-after", "--preserve-status", "--signal", "--verbose"}


ALLOWED_TEXT = ("allowed: -k/--kill-after, -s/--signal, --foreground, --preserve-status, "
                "-v/--verbose")


def _long_option(name: str) -> str:
    """The one GNU long option `name` abbreviates (at least `--k`-long), or a failure."""
    hits = [o for o in LONG_OPTIONS if len(name) >= 3 and o.startswith(name)]
    assert len(hits) == 1 and hits[0] in LONG_ALLOWED, (
        f"timeout option {name!r} is not one the exam can measure ({ALLOWED_TEXT})")
    return hits[0]


def _parse_timeout(tokens: list[str]) -> tuple[float, float]:
    """(cap, kill-after grace) in seconds from the words after `timeout` up to the command.
    Reads every GNU spelling of the kill-after grace; refuses any option it cannot measure."""
    grace, rest, i = 0.0, [], 0

    def value(attached: str | None) -> str:
        nonlocal i
        if attached is not None:
            i += 1
            return attached
        assert i + 1 < len(tokens), f"timeout option {tokens[i]!r} has no value"
        i += 2
        return tokens[i - 1]

    while i < len(tokens):
        t = tokens[i]
        if t.startswith("--"):
            name, eq, attached = t.partition("=")
            option = _long_option(name)
            if option in ("--kill-after", "--signal"):
                v = value(attached if eq else None)
                if option == "--kill-after":
                    grace = _seconds(v)
            else:
                assert not eq, f"timeout option {t!r} takes no value"
                i += 1
        elif t.startswith("-") and len(t) > 1:
            if t[:2] in ("-k", "-s"):
                v = value(t[2:] or None)
                if t[:2] == "-k":
                    grace = _seconds(v)
            else:
                assert t == "-v", (
                    f"timeout option {t!r} is not one the exam can measure ({ALLOWED_TEXT})")
                i += 1
        else:
            rest.append(t)
            i += 1
    assert len(rest) == 1, f"expected exactly one duration after the options, got {rest}"
    return _seconds(rest[0]), grace


def _line_timeouts() -> list[tuple[float, float]]:
    out = []
    for ln in _pull_lines():
        words = ln.split()
        assert "timeout" in words, ln
        tail = words[words.index("timeout") + 1:]
        end = tail.index("docker")
        out.append(_parse_timeout(tail[:end]))
    return out


def _waits() -> list[int]:
    m = re.search(r"for\s+\w+\s+in\s+([0-9 ]+);\s*do", _script())
    assert m, "no retry loop over numbers"
    return [int(w) for w in m.group(1).split()]


def test_each_pull_try_is_capped_between_one_and_120_seconds():
    for cap, _ in _line_timeouts():
        assert 1 <= cap <= TRY_CAP_MAX_SECONDS, f"per-try cap is {cap} s, D261 says 90 s (1..120)"


def test_three_capped_tries_and_their_waits_fit_inside_the_step_timeout():
    limit = int(_pull_step()[1]["timeout-minutes"]) * 60
    for cap, grace in _line_timeouts():
        worst = 3 * (cap + grace) + sum(_waits())
        assert worst < limit, f"one image's worst case {worst} s does not fit the step's {limit} s"


def test_there_are_three_tries_per_image_in_a_loop():
    script = _script()
    assert len(_waits()) == 3, "no retry loop over three tries"
    assert re.search(r"\bfor\s+\w+\s+in\s+\$images\b", script), "no loop over the image list"
    assert re.search(r"\bof 3\b", "\n".join(
        ln for ln in _code(script).splitlines() if "echo" in ln)), "no `of 3` in an echoed line"


def test_a_pull_failing_after_the_last_try_prints_one_error_line_naming_the_image_and_exits_1():
    script = _script()
    errors = [ln for ln in _code(script).splitlines() if "::error::" in ln]
    assert len(errors) == 1, errors
    assert re.search(r'::error::[^\n]*\$\{?img\}?', errors[0]), errors[0]
    assert re.search(r"\bexit 1\b", errors[0]), "the error line does not end the step with exit 1"


@pytest.mark.parametrize("image", MINIMUM)
def test_the_image_list_holds_the_explicit_minimum(image):
    assert _norm(image) in {_norm(i) for i in _listed_images()}, image


def test_the_image_list_has_no_duplicates():
    listed = [_norm(i) for i in _listed_images()]
    assert len(listed) == len(set(listed)), listed


def test_the_image_list_covers_every_docker_hub_base_of_the_three_dockerfiles():
    bases = _dockerfile_bases()
    assert {"node:22.12-slim", "python:3.12-slim", "ubuntu:24.04"} <= bases, bases
    missing = bases - {_norm(i) for i in _listed_images()}
    assert not missing, f"FROM bases not pulled: {sorted(missing)}"


def test_the_image_list_covers_every_image_the_docker_marked_tests_run_or_pull():
    used = _test_images()
    assert {"postgres:16", "postgres:16.4-alpine", "nginx:1.27.3-alpine", "alpine:3.20"} <= used
    missing = {_norm(u) for u in used} - {_norm(i) for i in _listed_images()}
    assert not missing, f"images the docker tests run but the step does not pull: {sorted(missing)}"


# --- run the script against a fake docker -------------------------------------------------

def _bash() -> str | None:
    path = shutil.which("bash")
    if not path or "system32" in path.lower().replace("\\", "/") or (
            os.name == "nt" and "wsl" in path.lower()):
        return None  # none, or the WSL launcher
    if os.name == "nt":
        try:
            probe = subprocess.run([path, "-c", "echo ok; uname -o"], capture_output=True,
                                   text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if probe.returncode != 0 or not re.search(r"Msys|Cygwin", probe.stdout):
            return None  # a WSL bash.exe found off System32 runs Linux, not this checkout's paths
    return path


def _run_script(tmp_path: Path, fail_first_n: int | None, only: str | None = None):
    """Run the step's script under `bash -e` with a fake docker. fail_first_n None: always fails;
    otherwise the first N pulls of every image fail (or only of `only`)."""
    bash = _bash()
    if bash is None:
        pytest.skip("no usable bash (Git Bash or Linux) on PATH")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "docker").write_bytes(
        b'#!/bin/bash\n'
        b'echo "$*" >> "$PWD/docker.log"\n'
        b'img="${@: -1}"\n'
        b'if [ "$FAIL_FIRST" = always ]; then echo "fake hub error" >&2; exit 1; fi\n'
        b'if [ -n "$ONLY" ] && [ "$img" != "$ONLY" ]; then exit 0; fi\n'
        b'n=$(grep -c -F -x -- "$*" "$PWD/docker.log")\n'
        b'if [ "$n" -le "$FAIL_FIRST" ]; then echo "fake hub error" >&2; exit 1; fi\n'
        b'exit 0\n')
    (bindir / "timeout").write_bytes(
        b'#!/bin/bash\n'
        b'echo "$*" >> "$PWD/timeout.log"\n'
        b'while [ "$#" -gt 0 ] && [ "$1" != docker ]; do shift; done\n'
        b'exec "$@"\n')
    (bindir / "sleep").write_bytes(b'#!/bin/bash\necho "$*" >> "$PWD/sleep.log"\nexit 0\n')
    (tmp_path / "step.sh").write_bytes(_script().replace("\r", "").encode("utf-8"))
    (tmp_path / "docker.log").write_bytes(b"")
    env = dict(os.environ, FAIL_FIRST="always" if fail_first_n is None else str(fail_first_n),
               ONLY=only or "")
    wrapper = 'export PATH="$PWD/bin:$PATH"; chmod +x bin/*; bash -e step.sh'
    return subprocess.run([bash, "-c", wrapper], cwd=tmp_path, env=env, capture_output=True,
                          text=True, timeout=60)


def test_a_docker_that_always_fails_fails_the_step_with_one_error_naming_the_first_image(tmp_path):
    first = _listed_images()[0]
    res = _run_script(tmp_path, None)
    assert res.returncode != 0, res.stdout
    errors = [ln for ln in (res.stdout + res.stderr).splitlines() if "::error::" in ln]
    assert len(errors) == 1, errors
    assert first in errors[0], errors[0]
    log = (tmp_path / "docker.log").read_text().splitlines()
    assert len(log) == 3, f"expected exactly 3 tries of the first image, saw {log}"
    assert all(first in ln for ln in log), log
    waits = [float(a.rstrip("s")) for a in _log(tmp_path, "sleep.log")
             if re.fullmatch(r"\d+(?:\.\d+)?s?", a)]
    assert sum(waits) > 0, "the waits between tries add up to 0"


def test_a_docker_failing_two_tries_still_pulls_every_image_and_the_step_passes(tmp_path):
    res = _run_script(tmp_path, 2)
    assert res.returncode == 0, res.stdout + res.stderr
    log = (tmp_path / "docker.log").read_text().splitlines()
    for image in _listed_images():
        assert sum(1 for ln in log if ln.split()[-1] == image) == 3, (image, log)
    assert "::error::" not in res.stdout + res.stderr


def test_a_later_image_failing_all_three_tries_is_the_one_named(tmp_path):
    images = _listed_images()
    last = images[-1]
    res = _run_script(tmp_path, 3, only=last)
    assert res.returncode != 0
    errors = [ln for ln in (res.stdout + res.stderr).splitlines() if "::error::" in ln]
    assert len(errors) == 1 and last in errors[0], errors


def _log(tmp_path: Path, name: str) -> list[str]:
    path = tmp_path / name
    return path.read_text().splitlines() if path.exists() else []


def test_the_sleeps_and_timeouts_the_script_runs_fit_inside_the_step_timeout(tmp_path):
    res = _run_script(tmp_path, None)
    assert res.returncode != 0
    sleeps = _log(tmp_path, "sleep.log")
    assert sleeps, "the script never slept between tries"
    for arg in sleeps:
        assert re.fullmatch(r"\d+(?:\.\d+)?s?", arg), (
            f"sleep argument {arg!r} is not a number of seconds (digits, optional s)")
    cap_lines = _log(tmp_path, "timeout.log")
    assert len(cap_lines) == 3, cap_lines
    limit = int(_pull_step()[1]["timeout-minutes"]) * 60
    worst = 0.0
    for ln in cap_lines:
        words = ln.split()
        cap, grace = _parse_timeout(words[:words.index("docker")])
        assert 1 <= cap <= TRY_CAP_MAX_SECONDS, ln
        worst += cap + grace
    worst += sum(float(a.rstrip("s")) for a in sleeps)
    assert worst < limit, f"one image's measured worst case {worst} s vs the step's {limit} s"


def test_a_docker_that_always_succeeds_pulls_each_image_exactly_once(tmp_path):
    res = _run_script(tmp_path, 0)
    assert res.returncode == 0, res.stdout + res.stderr
    log = _log(tmp_path, "docker.log")
    assert [ln.split()[-1] for ln in log] == _listed_images(), log
