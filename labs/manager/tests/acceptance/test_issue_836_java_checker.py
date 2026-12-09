"""Exam for #836: the one-JVM checker `lf-javacheck` of the Java image (spec P5, plan task 6).

Static cases (no Docker) read files:
  - labs/images/java/checker/ : Java sources (plain JDK, no libraries) and README.md
  - labs/images/java/Dockerfile : builds /opt/lf/javacheck.jar, installs /usr/local/bin/lf-javacheck
  - .github/workflows/ci.yml, job `image-java` : a step before the push starts 6 containers at
    `--memory 384m --cpus 1` at once and fails when a check takes 15 s or more (the capacity
    criterion; it is a CI step, never a load test on the server)

Docker cases (`@pytest.mark.docker`, run in CI's docker shards) build labs/images/java (or use
$LF_LAB_JAVA_IMAGE) and run the checker inside it with production-like flags: `--network none`,
`--memory 384m` (swap equal), `--cpus 1`, `--cap-drop ALL`, tmpfs on /home/student and /tmp.
The fixtures are the folders under java_checker/ (Java sources and cases files).

The contract this exam pins (the plan leaves these details open)
----------------------------------------------------------------
Command: `lf-javacheck <src-dir> <MainClass> <cases-file> [--case-timeout-s N] [--lang en|he]`,
run as `student`. It must work through each of: `su student -s /bin/sh -c '...'` started by root
(the path of the check scripts; the container has SETUID and SETGID), `docker run -u student`,
and `su - student -c '...'`. It is a wrapper script in /usr/local/bin that starts one JVM from
/opt/lf/javacheck.jar. Exit code 0 whenever it printed verdicts, compile failure included; a
usage error (wrong number of arguments) exits 2.

Cases file: one case per line, the arguments of `main` split on blanks. Empty lines and lines
starting with `#` are not cases. Cases are numbered 1, 2, ... in file order. Every case gets the
same empty stdin (end of input at once, even when the checker's own stdin is an open pipe).

Language: `--lang en` (default) or `--lang he` picks the language of the plain compile messages.

Output, on stdout, UTF-8 whatever the container locale is (the image has no locale, so the
checker must not rely on the default stdout encoding), nothing else:
  - compile failed: exactly one line `C fail <line> <message>` (the first error; <line> is the
    line number javac reports for it) and no `X` lines.
  - compile worked: the line `C ok`, then one line per case in case order:
    `X <case> <rc> <stdout of the case with line breaks written as |>` (the final line break of
    the output is dropped, so "Hello\\nWorld\\n" is `Hello|World`; a case with no output is
    `X <case> <rc>`), or `X <case> T` for a case that was not run because time ran out.
  Return codes: 0 main returned; 1 System.exit (any status) or an uncaught exception; 124 the
  case ran longer than the per-case limit (default 4 s, `--case-timeout-s N` overrides it); 137
  out of memory. `T` is only allowed for cases that come after a case that had to be abandoned
  (124); in every other run each case gets a real verdict. One case never ends the checker.
  The line `Picked up JAVA_TOOL_OPTIONS: ...` (every JVM of the image prints it on stderr) is
  neither shown to the student (stdout and stderr of the checker) nor taken for a compile error.
  The checker compiles `<src-dir>/*.java` once and runs all cases in one JVM; when it returns,
  no `java` process is left.

Plain compile messages (match is on key words, in the order of the plan's list):
  1 missing `;`           en: contains `;` and "missing"
  2 unknown name          the message contains the unknown name
  3 incompatible types    contains both type names, here `String` and `int`
  4 missing return        contains `return`
  5 public class in a wrongly named file: contains the class name
  6 unclosed string       en: contains "string" or "quote"
  7 missing `}`           contains `}`
  he: the same facts (the code tokens above stay as they are) with at least one Hebrew letter,
  and a message that is not the en one. Neither language shows javac's own wording ("cannot find
  symbol", "incompatible types", "reached end of file", "unclosed string literal", "missing
  return statement", "should be declared in a file named", "error:", ".java:").

Docker shards: docker_shard.py packs files it has no time for by their case count, so no entry
in scripts/ci/docker_shard_times.json is needed for this file.
"""

from __future__ import annotations

import io
import os
import re
import subprocess
import tarfile
import time
from dataclasses import dataclass, field
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO_ROOT = next(p for p in HERE.parents if (p / "labs").is_dir() and (p / ".github").is_dir())
JAVA_DIR = REPO_ROOT / "labs" / "images" / "java"
CHECKER_DIR = JAVA_DIR / "checker"
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
FIXTURES = HERE / "java_checker"
JOB = "image-java"
IMAGE_REPO = "ghcr.io/shashkist/lf-lab-java"
EXAM_TAG = "lf-lab-java:exam"
BUILD_CAPS = (540, 300)  # attempt 1; one retry only after a timeout (D250)
HEBREW = re.compile("[֐-׿]")
RAW_JAVAC = (
    "cannot find symbol",
    "incompatible types",
    "reached end of file",
    "unclosed string literal",
    "missing return statement",
    "should be declared in a file named",
    "error:",
    ".java:",
)


# ------------------------------------------------------------------ static helpers


def _read(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(REPO_ROOT)} is missing"
    return path.read_text(encoding="utf-8")


def _logical(text: str) -> str:
    return re.sub(r"\\\r?\n", " ", text)


def _job() -> dict:
    yaml = pytest.importorskip("yaml")
    jobs = (yaml.safe_load(_read(CI)) or {}).get("jobs") or {}
    assert JOB in jobs, f"ci.yml has no job {JOB}"
    return jobs[JOB]


def _steps() -> list[dict]:
    steps = _job().get("steps") or []
    assert steps, f"{JOB} has no steps"
    return steps


def _run(step: dict) -> str:
    return str(step.get("run", ""))


def _checker_sources() -> list[Path]:
    assert CHECKER_DIR.is_dir(), "labs/images/java/checker/ is missing"
    return sorted(CHECKER_DIR.rglob("*.java"))


# ------------------------------------------------------------------ static: files


def test_checker_folder_has_java_sources_and_a_readme():
    assert _checker_sources(), "labs/images/java/checker/ holds no .java source"
    assert (CHECKER_DIR / "README.md").is_file(), "labs/images/java/checker/README.md is missing"


def test_checker_sources_are_plain_jdk_without_libraries():
    sources = _checker_sources()
    assert sources, "no checker sources"
    for src in sources:
        for imp in re.findall(r"^\s*import\s+(?:static\s+)?([\w.]+)", _read(src), re.M):
            assert re.match(r"(java|javax|jdk)\.", imp), f"{src.name} imports {imp}, not the JDK"


def test_dockerfile_builds_the_jar_and_installs_the_wrapper():
    flat = _logical(_read(JAVA_DIR / "Dockerfile"))
    assert "/opt/lf/javacheck.jar" in flat, "the Dockerfile never makes /opt/lf/javacheck.jar"
    assert "/usr/local/bin/lf-javacheck" in flat, "the Dockerfile never installs the wrapper"
    assert re.search(r"COPY\s+(?:--\S+\s+)*checker\b", flat), (
        "checker/ is not copied into the image"
    )
    assert re.search(r"\bjavac\b", flat) and re.search(r"\bjar\b", flat), (
        "the jar is not built from the sources with javac and jar"
    )
    assert re.search(r"chmod\b[^&;|]*\b(0?755|a\+x|\+x)\b", flat), (
        "the wrapper is not made executable"
    )


def test_readme_documents_the_interface_for_content_authors():
    text = _read(CHECKER_DIR / "README.md")
    for needle in (
        "lf-javacheck",
        "--case-timeout-s",
        "--lang",
        "C ok",
        "C fail",
        "X ",
        "124",
        "137",
        "System.exit",
        "stdin",
        "he",
    ):
        assert needle in text, f"the README does not mention {needle!r}"
    assert re.search(r"\bT\b", text), "the README does not explain the `T` result"
    assert re.search(r"cases", text, re.I), "the README does not describe the cases file"


# ------------------------------------------------------------------ static: ci.yml


def _capacity_step() -> str:
    """Run text of the steps of image-java between the build and the first push."""
    steps = _steps()
    first_build = next(i for i, s in enumerate(steps) if re.search(r"docker\s+build", _run(s)))
    pushes = [i for i, s in enumerate(steps) if "docker push" in _run(s)]
    assert pushes, "no docker push step"
    cands = [
        _logical(_run(s)) for s in steps[first_build + 1 : pushes[0]] if "lf-javacheck" in _run(s)
    ]
    assert cands, "no step between the build and the push runs lf-javacheck"
    return "\n".join(cands)


def test_ci_capacity_step_runs_the_checker_in_six_containers_at_once_before_pushing():
    run = _capacity_step()
    assert re.search(
        r"seq\s+1\s+6\b|\{1\.\.6\}|\b1 2 3 4 5 6\b|-le\s+6\b|-lt\s+7\b|<=?\s*6\b", run
    ), "the capacity step does not start 6 containers"
    assert re.search(r"&\s*$|&\s*\n|&\s*;|&\s*done", run), (
        "the 6 checks are not started in parallel"
    )
    assert re.search(r"^\s*wait\b|;\s*wait\b|\bwait\s+\$", run, re.M), (
        "the step never waits for them"
    )
    assert re.search(rf"{re.escape(IMAGE_REPO)}:\$\{{\{{\s*github\.sha\s*\}}\}}", run), (
        "the capacity step does not use the image built for this commit"
    )


def test_ci_capacity_step_uses_the_production_limits_as_student():
    run = _capacity_step()
    assert re.search(r"--memory[ =]384m|-m\s+384m", run), "no --memory 384m"
    assert re.search(r"--cpus[ =]1\b", run), "no --cpus 1"
    assert re.search(r"--network[ =]none", run), "no --network none"
    assert re.search(r"-u\s+student|--user[ =]student|su\s+(-\s+)?student|-u\s+1001", run), (
        "the checker is not run as student"
    )


def test_ci_capacity_step_fails_a_check_that_takes_15_seconds_or_more():
    run = _capacity_step()
    bound = (
        r"(-lt|-le|-gt|-ge)\s+\$?\{?\(?15\b|(<|>)=?\s*15\b|\b15000\b|\btimeout\s+(-\S+\s+)*15\b"
        r"|\b15\s*s\b|\bMAX_S=15\b|\b15\b.*(too slow|slower|limit)"
    )
    assert re.search(bound, run), "the 15 s bound is not stated in the capacity step"
    assert re.search(
        r"\bexit\s+1\b|\bfalse\b|\|\|\s*\{?\s*(echo|exit)|\bset -e\b|\bwait\s+\$", run
    ), "nothing makes the step fail when a check is slower"


# ------------------------------------------------------------------ docker helpers


def _docker(*args: str, timeout: int = 600, stdin: bytes | None = None):
    return subprocess.run(["docker", *args], capture_output=True, timeout=timeout, input=stdin)


def _text(b: bytes) -> str:
    return b.decode("utf-8", errors="replace")


_BUILT: dict[str, object] = {}


def _build_java_image() -> str:
    env = os.environ.get("LF_LAB_JAVA_IMAGE")
    if env:
        return env
    if "tag" in _BUILT:
        return str(_BUILT["tag"])
    if "error" in _BUILT:
        raise AssertionError(str(_BUILT["error"]))
    if not (JAVA_DIR / "Dockerfile").is_file():
        _BUILT["error"] = "labs/images/java/Dockerfile is missing"
        raise AssertionError(_BUILT["error"])
    cmd = ["docker", "build", "-t", EXAM_TAG]
    mirrors = os.environ.get("LF_APT_MIRRORS")
    if mirrors:
        cmd += ["--build-arg", f"APT_MIRRORS={mirrors}"]
    cmd.append(str(JAVA_DIR))
    started = time.monotonic()
    reasons: list[str] = []
    for attempt, cap in enumerate(BUILD_CAPS, start=1):
        try:
            # subprocess.run kills the docker client when the timeout expires and reaps it
            res = subprocess.run(cmd, capture_output=True, timeout=cap)
        except subprocess.TimeoutExpired as exc:
            partial = _text(exc.stdout or b"") + "\n" + _text(exc.stderr or b"")
            tail = "\n".join(partial.strip().splitlines()[-20:])
            reasons.append(f"attempt {attempt} timed out after {cap} s; last output:\n{tail}")
            continue  # only a timeout is retried
        if res.returncode == 0:
            _BUILT["tag"] = EXAM_TAG
            return EXAM_TAG
        out = _text(res.stdout) + "\n" + _text(res.stderr)
        tail = "\n".join(out.strip().splitlines()[-20:])
        reasons.append(f"attempt {attempt} failed (exit {res.returncode}); last output:\n{tail}")
        break  # a build that ran and failed is not retried
    elapsed = round(time.monotonic() - started)
    _BUILT["error"] = (
        f"docker build of {EXAM_TAG} did not succeed ({elapsed} s elapsed; "
        f"caps {BUILD_CAPS[0]} s, then {BUILD_CAPS[1]} s after a timeout); "
        + "; ".join(reasons)
    )
    raise AssertionError(_BUILT["error"])


@pytest.fixture(scope="module")
def java_image() -> str:
    return _build_java_image()


def _fixture_tar() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for p in sorted(FIXTURES.rglob("*")):
            name = str(p.relative_to(FIXTURES)).replace(os.sep, "/")
            if p.is_dir():
                info = tarfile.TarInfo(name)
                info.type = tarfile.DIRTYPE
                info.mode = 0o755
                tar.addfile(info)
                continue
            data = p.read_bytes()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


@dataclass
class Spec:
    """One run of lf-javacheck inside the container."""

    name: str
    dir: str
    main: str = "Main"
    cases: str = "cases.txt"
    extra: str = ""
    open_stdin: bool = False
    wrap_s: int = 0  # >0: run under `timeout <wrap_s>` so a checker that waits forever cannot hang


@dataclass
class Run:
    lines: list[str] = field(default_factory=list)
    rc: int | None = None
    ms: int | None = None


@dataclass
class Group:
    runs: dict[str, Run]
    stderr: str
    stdout: str
    java_left: bool | None
    docker_rc: int
    tmp_left: list[str] = field(default_factory=list)  # /tmp/lfjc* entries after the runs


# How the check scripts start things: root, `su student -s /bin/sh -c`, caps SETUID/SETGID.
MODES = {
    "root_su": (
        'su student -s /bin/sh -c "$1"',
        ["-u", "root", "--cap-add", "SETUID", "--cap-add", "SETGID"],
    ),
    "su_login": (
        'su - student -c "$1"',
        ["-u", "root", "--cap-add", "SETUID", "--cap-add", "SETGID"],
    ),
    "student": ('sh -c "$1"', ["-u", "student"]),
}


def _script(mode: str, specs: list[Spec]) -> str:
    launch = MODES[mode][0]
    parts = [
        f"L() {{ {launch}; }}",
        'R() { echo "@@BEGIN $1"; s=$(date +%s%N); L "$2"; rc=$?; e=$(date +%s%N); echo; '
        'echo "@@RC $rc"; echo "@@MS $(( (e - s) / 1000000 ))"; echo "@@END"; }',
        "L 'mkdir -p /home/student/w && tar -xf - -C /home/student/w' || echo '@@PREP_FAILED'",
    ]
    for s in specs:
        guard = f"timeout {s.wrap_s} " if s.wrap_s else ""
        cmd = f"cd /home/student/w/{s.dir} && {guard}lf-javacheck . {s.main} {s.cases} {s.extra}"
        pipe = "(sleep 25 2>/dev/null &) | " if s.open_stdin else ""
        parts.append(f"{pipe}R '{s.name}' '{cmd}'")
    parts.append("sleep 1")
    parts.append(
        "if pgrep -x java >/dev/null; then echo '@@JAVA left'; else echo '@@JAVA none'; fi"
    )
    parts.append('for d in /tmp/lfjc*; do [ -e "$d" ] && echo "@@TMP $d"; done; true')
    return "\n".join(parts) + "\n"


def _parse(out: str) -> tuple[dict[str, Run], bool | None]:
    runs: dict[str, Run] = {}
    cur: Run | None = None
    java_left: bool | None = None
    for raw in out.splitlines():
        line = raw.rstrip("\r")
        if line.startswith("@@BEGIN "):
            cur = runs.setdefault(line[8:], Run())
        elif line.startswith("@@RC ") and cur:
            cur.rc = int(line[5:])
        elif line.startswith("@@MS ") and cur:
            cur.ms = int(line[5:])
        elif line == "@@END":
            cur = None
        elif line.startswith("@@JAVA "):
            java_left = line.endswith("left")
        elif cur is not None and line.strip():
            cur.lines.append(line)
    return runs, java_left


_GROUPS: dict[tuple, Group] = {}


def _group(image: str, mode: str, specs: list[Spec]) -> Group:
    key = (
        image,
        mode,
        tuple((s.name, s.dir, s.main, s.cases, s.extra, s.open_stdin, s.wrap_s) for s in specs),
    )
    if key in _GROUPS:
        return _GROUPS[key]
    flags = [
        "--rm",
        "-i",
        "--entrypoint",
        "sh",
        *MODES[mode][1],
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "-w",
        "/home/student",
        "--memory",
        "384m",
        "--memory-swap",
        "384m",
        "--cpus",
        "1",
        "--network",
        "none",
        "--pids-limit",
        "256",
        "--tmpfs",
        "/home/student:size=128m,mode=0755,uid=1001,gid=1001,exec",
        "--tmpfs",
        "/tmp:size=64m,mode=1777,exec",
    ]
    res = _docker(
        "run", *flags, image, "-c", _script(mode, specs), timeout=900, stdin=_fixture_tar()
    )
    out = _text(res.stdout)
    runs, java_left = _parse(out)
    group = Group(runs, _text(res.stderr), out, java_left, res.returncode)
    group.tmp_left = [ln[6:].strip() for ln in out.splitlines() if ln.startswith("@@TMP ")]
    assert "@@PREP_FAILED" not in out, f"could not copy the fixtures in:\n{out}\n{group.stderr}"
    _GROUPS[key] = group
    return group


def _one(image: str, mode: str, spec: Spec) -> tuple[Run, Group]:
    g = _group(image, mode, [spec])
    assert spec.name in g.runs, f"the run never started:\n{g.stdout}\n{g.stderr}"
    return g.runs[spec.name], g


VERDICT = re.compile(r"^(C ok|C fail \d+ .+|X \d+ (\d+|T)( .*)?)$")


def _x(run: Run) -> dict[int, tuple[str, str]]:
    """case number -> (rc or T, output)."""
    out = {}
    for ln in run.lines:
        m = re.match(r"^X (\d+) (\d+|T)(?: (.*))?$", ln)
        if m:
            out[int(m.group(1))] = (m.group(2), m.group(3) or "")
    return out


def _debug(run: Run, g: Group) -> str:
    return f"stdout lines: {run.lines}\nrc: {run.rc}\ncontainer stderr:\n{g.stderr[-1500:]}"


def _no_picked_up(run: Run, g: Group) -> None:
    assert "Picked up" not in "\n".join(run.lines), f"the JVM notice reached stdout:\n{run.lines}"
    assert "Picked up" not in g.stderr, f"the JVM notice reached stderr:\n{g.stderr[-1500:]}"
    assert "JAVA_TOOL_OPTIONS" not in "\n".join(run.lines), run.lines


# ------------------------------------------------------------------ docker: the image


@pytest.mark.docker
def test_docker_image_builds(java_image):
    assert java_image


@pytest.mark.docker
def test_docker_the_jar_and_the_wrapper_are_in_the_image(java_image):
    res = _docker(
        "run",
        "--rm",
        "--entrypoint",
        "sh",
        "-u",
        "student",
        java_image,
        "-c",
        "test -f /opt/lf/javacheck.jar && echo JAR; "
        "test -x /usr/local/bin/lf-javacheck && echo BIN",
    )
    out = _text(res.stdout)
    assert "JAR" in out and "BIN" in out, f"{out}\n{_text(res.stderr)}"


@pytest.mark.docker
def test_docker_a_wrong_number_of_arguments_is_a_usage_error(java_image):
    r, g = _one(java_image, "student", Spec("usage", "ok", main="", cases=""))
    assert r.rc == 2, f"a usage error must exit 2, got {r.rc}"
    assert "C ok" not in r.lines, _debug(r, g)


# ------------------------------------------------------------------ docker: a correct program

OK_SPEC = Spec("ok", "ok")


def _ok_run(image: str, mode: str) -> tuple[Run, Group]:
    return _one(image, mode, OK_SPEC)


@pytest.mark.docker
@pytest.mark.parametrize("mode", list(MODES))
def test_docker_a_correct_program_passes_all_cases_in_one_jvm_start(java_image, mode):
    r, g = _ok_run(java_image, mode)
    assert r.rc == 0, _debug(r, g)
    lines = r.lines
    assert lines[:1] == ["C ok"], _debug(r, g)
    assert all(VERDICT.match(ln) for ln in lines), f"a line outside the format:\n{_debug(r, g)}"
    x = _x(r)
    assert sorted(x) == [1, 2, 3, 4, 5, 6], _debug(r, g)
    assert x[1] == ("0", "5"), _debug(r, g)
    assert x[2] == ("0", "30"), _debug(r, g)
    assert x[3][0] == "0" and re.fullmatch(r"Hello\|World\|?", x[3][1]), _debug(r, g)
    pids = {x[k][1].strip().rstrip("|") for k in (4, 5, 6)}
    assert all(x[k][0] == "0" for k in (4, 5, 6)), _debug(r, g)
    assert len(pids) == 1 and next(iter(pids)).isdigit(), (
        f"cases 4-6 ran in different JVMs (pids {sorted(pids)}):\n{_debug(r, g)}"
    )


@pytest.mark.docker
@pytest.mark.parametrize("mode", list(MODES))
def test_docker_the_jvm_options_notice_never_reaches_the_student(java_image, mode):
    r, g = _ok_run(java_image, mode)
    assert r.lines, _debug(r, g)
    _no_picked_up(r, g)


@pytest.mark.docker
def test_docker_a_check_at_384m_and_one_cpu_takes_under_15_seconds(java_image):
    r, g = _ok_run(java_image, "root_su")
    assert r.lines[:1] == ["C ok"], _debug(r, g)
    assert r.ms is not None and r.ms < 15000, f"the sample check took {r.ms} ms\n{_debug(r, g)}"


# ------------------------------------------------------------------ docker: compile errors

# name -> (directory, main class, expected line, words in the en message, tokens kept in he)
COMPILE = {
    "semicolon": ("err_semicolon", "Main", 3, [";", "missing"], [";"]),
    "unknown_name": ("err_unknown", "Main", 4, ["totl"], ["totl"]),
    "incompatible_types": ("err_types", "Main", 3, ["String", "int"], ["String", "int"]),
    "missing_return": ("err_return", "Main", 6, ["return"], ["return"]),
    "wrong_file_name": ("err_public", "Greeter", 3, ["Greeter"], ["Greeter"]),
    "unclosed_string": ("err_string", "Main", 3, [], []),
    "missing_brace": ("err_brace", "Main", 4, ["}"], ["}"]),
}


def _compile_specs() -> list[Spec]:
    specs = []
    for name, (d, main, *_rest) in COMPILE.items():
        for lang in ("en", "he"):
            specs.append(Spec(f"{name}.{lang}", d, main, "../one_case.txt", f"--lang {lang}"))
    specs.append(Spec("default_lang", "err_semicolon", "Main", "../one_case.txt"))
    specs.append(Spec("two_errors", "err_two", "Main", "../one_case.txt"))
    return specs


@pytest.fixture(scope="module")
def compile_group(java_image) -> Group:
    return _group(java_image, "root_su", _compile_specs())


def _fail_line(g: Group, name: str) -> tuple[int, str]:
    assert name in g.runs, f"the run {name} never started:\n{g.stdout[-1500:]}\n{g.stderr[-800:]}"
    r = g.runs[name]
    assert r.lines, f"{name}: no output at all (rc {r.rc})\n{g.stderr[-800:]}"
    assert len(r.lines) == 1, f"a compile failure must print one `C fail` line only:\n{r.lines}"
    m = re.match(r"^C fail (\d+) (.+)$", r.lines[0])
    assert m, f"not a `C fail <line> <message>` line: {r.lines[0]!r}"
    assert r.rc == 0, f"{name}: the checker exited {r.rc} after printing a verdict"
    return int(m.group(1)), m.group(2)


@pytest.mark.docker
@pytest.mark.parametrize("name", list(COMPILE))
def test_docker_compile_error_in_english_gives_the_line_and_a_plain_message(compile_group, name):
    _d, _main, line, words, _tokens = COMPILE[name]
    got_line, msg = _fail_line(compile_group, f"{name}.en")
    assert got_line == line, f"line {got_line}, expected {line}: {msg}"
    for w in words:
        assert w.lower() in msg.lower(), f"the message {msg!r} lacks {w!r}"
    if name == "unclosed_string":
        assert re.search(r"string|quote", msg, re.I), msg
    low = msg.lower()
    assert not [p for p in RAW_JAVAC if p in low], f"raw javac wording in {msg!r}"
    assert len(msg.split()) >= 3, f"too short to be a plain sentence: {msg!r}"


@pytest.mark.docker
@pytest.mark.parametrize("name", list(COMPILE))
def test_docker_compile_error_in_hebrew_gives_the_same_line_and_a_hebrew_message(
    compile_group, name
):
    _d, _main, line, _words, tokens = COMPILE[name]
    got_line, msg = _fail_line(compile_group, f"{name}.he")
    assert got_line == line, f"line {got_line}, expected {line}: {msg}"
    assert HEBREW.search(msg), f"no Hebrew letter in {msg!r} (is stdout UTF-8 without a locale?)"
    for t in tokens:
        assert t in msg, f"the message {msg!r} lacks {t!r}"
    _l, en_msg = _fail_line(compile_group, f"{name}.en")
    assert msg != en_msg
    assert not [p for p in RAW_JAVAC if p in msg.lower()], f"raw javac wording in {msg!r}"


@pytest.mark.docker
def test_docker_hebrew_survives_a_container_without_a_locale(java_image):
    # `docker run -u student` has no LANG (POSIX); only `su` brings C.UTF-8 in. The checker must
    # write UTF-8 itself.
    spec = Spec("he_plain", "err_semicolon", "Main", "../one_case.txt", "--lang he")
    r, g = _one(java_image, "student", spec)
    assert len(r.lines) == 1, _debug(r, g)
    assert HEBREW.search(r.lines[0]), f"the Hebrew message was written as {r.lines[0]!r}"


@pytest.mark.docker
def test_docker_the_default_language_is_english(compile_group):
    default = _fail_line(compile_group, "default_lang")
    assert default == _fail_line(compile_group, "semicolon.en")


@pytest.mark.docker
def test_docker_only_the_first_compile_error_is_reported(compile_group):
    line, msg = _fail_line(compile_group, "two_errors")
    assert line == 3 and "first" in msg and "second" not in msg, (line, msg)


@pytest.mark.docker
def test_docker_a_compile_failure_never_shows_the_jvm_options_notice(compile_group):
    assert "Picked up" not in compile_group.stderr, compile_group.stderr[-1500:]
    for name, r in compile_group.runs.items():
        assert "Picked up" not in "\n".join(r.lines), f"{name}: {r.lines}"
        assert not r.lines[0].startswith("C fail") or "JAVA_TOOL" not in r.lines[0], r.lines


@pytest.mark.docker
def test_docker_no_java_process_is_left_after_compile_errors(compile_group):
    assert all(r.lines for r in compile_group.runs.values()), "the checker printed nothing"
    assert compile_group.java_left is False, "a java process outlived the checker"


# ------------------------------------------------------------------ docker: bad cases


@pytest.mark.docker
def test_docker_system_exit_in_case_2_still_gives_verdicts_for_cases_1_and_3(java_image):
    r, g = _one(java_image, "root_su", Spec("exit", "exit"))
    x = _x(r)
    assert r.lines[:1] == ["C ok"], _debug(r, g)
    assert x[1][0] == "0" and x[1][1].startswith("one"), _debug(r, g)
    assert x[2][0] == "1", f"System.exit must give rc 1:\n{_debug(r, g)}"
    assert x[3][0] == "0" and x[3][1].startswith("three"), _debug(r, g)
    assert "after quit" not in x[2][1], "code after System.exit ran"
    assert r.rc == 0, _debug(r, g)
    assert g.java_left is False, "a java process is left after System.exit"


@pytest.mark.docker
def test_docker_an_uncaught_exception_ends_only_that_case_with_rc_1(java_image):
    r, g = _one(java_image, "root_su", Spec("boom", "boom"))
    x = _x(r)
    assert x[1] == ("0", "a"), _debug(r, g)
    assert x[2][0] == "1" and x[2][1].startswith("before"), _debug(r, g)
    assert x[3] == ("0", "b"), _debug(r, g)


@pytest.mark.docker
def test_docker_an_endless_loop_in_case_1_is_rc_124_and_later_cases_run_or_show_t(java_image):
    r, g = _one(java_image, "root_su", Spec("loop", "loop"))
    x = _x(r)
    assert r.lines[:1] == ["C ok"], _debug(r, g)
    assert x.get(1, ("", ""))[0] == "124", f"an endless loop must be rc 124:\n{_debug(r, g)}"
    for k, word in ((2, "two"), (3, "three")):
        assert k in x, f"no verdict line for case {k}:\n{_debug(r, g)}"
        assert x[k] == ("0", word) or x[k] == ("T", ""), _debug(r, g)
    assert r.rc == 0, _debug(r, g)
    assert g.java_left is False, "the endless loop left a java process behind"


@pytest.mark.docker
def test_docker_the_default_case_timeout_is_4_seconds(java_image):
    r, g = _one(java_image, "root_su", Spec("loop", "loop"))
    assert r.ms is not None and 3500 <= r.ms <= 30000, (
        f"the whole check took {r.ms} ms: expected one 4 s wait for case 1 and no more than "
        f"a few seconds besides\n{_debug(r, g)}"
    )


@pytest.mark.docker
def test_docker_case_timeout_s_option_sets_the_limit(java_image):
    specs = [
        Spec("short", "loop", extra="--case-timeout-s 1"),
        Spec("long", "loop", extra="--case-timeout-s 7"),
    ]
    g = _group(java_image, "root_su", specs)
    short, long_ = g.runs["short"], g.runs["long"]
    assert _x(short).get(1, ("",))[0] == "124", _debug(short, g)
    assert _x(long_).get(1, ("",))[0] == "124", _debug(long_, g)
    assert short.ms is not None and long_.ms is not None
    assert long_.ms - short.ms >= 3000, (
        f"--case-timeout-s 1 took {short.ms} ms and 7 took {long_.ms} ms; the option is ignored"
    )
    assert g.java_left is False


@pytest.mark.docker
def test_docker_a_heap_filling_case_is_rc_137_and_the_checker_goes_on(java_image):
    r, g = _one(java_image, "root_su", Spec("oom", "oom"))
    x = _x(r)
    assert r.lines[:1] == ["C ok"], _debug(r, g)
    assert x.get(1, ("", ""))[0] == "137", f"out of memory must be rc 137:\n{_debug(r, g)}"
    assert 2 in x and x[2] in (("0", "two"), ("T", "")), _debug(r, g)
    assert r.rc == 0, _debug(r, g)
    assert g.java_left is False, "a java process is left after the out-of-memory case"


@pytest.mark.docker
def test_docker_reading_system_in_gets_end_of_input_at_once_even_on_an_open_pipe(java_image):
    r, g = _one(java_image, "root_su", Spec("stdin", "stdin", open_stdin=True))
    x = _x(r)
    assert x.get(1) == ("0", "byte -1"), f"System.in.read() must give -1:\n{_debug(r, g)}"
    assert x.get(2) == ("0", "line null"), _debug(r, g)
    assert x.get(3) == ("0", "scanner false"), _debug(r, g)
    assert r.ms is not None and r.ms < 15000, f"stdin reads made the check wait ({r.ms} ms)"
    assert g.java_left is False


@pytest.mark.docker
def test_docker_no_java_process_is_left_after_a_correct_run(java_image):
    r, g = _ok_run(java_image, "root_su")
    assert r.lines[:1] == ["C ok"], _debug(r, g)
    assert g.java_left is False, "a java process outlived the checker"


# ------------------------------------------------------------------ docker: review round 1 (D245)
#
# The contract these cases add (every earlier case above stays as it is):
#   - One case's trouble never ends the checker, whatever the case prints. A case that prints
#     without end is `X <case> 124`, and the cases after it get a verdict or `T`.
#   - After the FIRST 124 the checker does not run another case: every later case is printed as
#     `X <case> T` (exactly that line) and the checker exits 0. So a check with many spinning cases
#     takes the case timeout plus the compile and JVM start, never one timeout per case: at most
#     ROUND1_SLACK_MS beyond the timeout (the 384 MB / 1 CPU start of the sample check is ~3-4 s).
#   - Output of an abandoned case never shows in a later case's line.
#   - The output of one case is capped: no `X` line is longer than MAX_X_LINE characters (2 MB of
#     output was one line before). The first part of the output stays; the cap is the implementer's
#     choice at or below that line length.
#   - The case runs like `java <Main> <args>`: `class Main` need not be public; static fields
#     and static initialisers start fresh in every case (a class loader per case); threads the
#     program started and did not mark as daemon are waited for, and their output belongs to
#     their own case, within the case time limit (a thread that never ends is 124); daemon
#     threads are not waited for.
#   - The checker's stderr is empty of JVM and security-manager warnings
#     (`WARNING: ... setSecurityManager ...`, `Picked up JAVA_TOOL_OPTIONS`).
#   - `--case-timeout-s` below 1 (0, -1) is a usage error: exit 2, no `C ok`, no `X` line.

ROUND1_TIMEOUT_S = 2
ROUND1_SLACK_MS = 6000
MAX_X_LINE = 1_000_000


def _round1_specs() -> list[Spec]:
    cap = f"--case-timeout-s {ROUND1_TIMEOUT_S}"
    return [
        Spec("printloop", "printloop", extra=cap, wrap_s=90),
        Spec("leak", "leak", extra=cap, wrap_s=90),
        Spec("spinmany", "spinmany", extra=cap, wrap_s=90),
        Spec("nonpublic", "nonpublic", wrap_s=60),
        Spec("statics", "statics", wrap_s=60),
        Spec("threads", "threads", wrap_s=60),
        Spec("daemon", "threads", cases="daemon.txt", wrap_s=60),
        Spec("hang", "threads", cases="hang.txt", extra=cap, wrap_s=60),
        Spec("zero", "ok", extra="--case-timeout-s 0", wrap_s=60),
        Spec("negative", "ok", extra="--case-timeout-s -1", wrap_s=60),
    ]


@pytest.fixture(scope="module")
def round1(java_image) -> Group:
    return _group(java_image, "root_su", _round1_specs())


def _r1(g: Group, name: str) -> Run:
    assert name in g.runs, f"the run {name} never started:\n{g.stdout[-1500:]}\n{g.stderr[-800:]}"
    return g.runs[name]


@pytest.mark.docker
def test_docker_a_printing_endless_loop_is_rc_124_and_never_ends_the_checker(round1):
    r = _r1(round1, "printloop")
    x = _x(r)
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    assert x.get(1, ("", ""))[0] == "124", f"case 1 must be `X 1 124`:\n{_debug(r, round1)}"
    for k, word in ((2, "two"), (3, "three")):
        assert k in x, f"no verdict line for case {k}:\n{_debug(r, round1)}"
        assert x[k] in (("0", word), ("T", "")), _debug(r, round1)
    assert r.rc == 0, _debug(r, round1)


@pytest.mark.docker
def test_docker_the_output_of_one_case_is_capped(round1):
    r = _r1(round1, "printloop")
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    longest = max((len(ln) for ln in r.lines), default=0)
    assert longest <= MAX_X_LINE, f"an X line of {longest} characters; the output is not capped"
    assert r.rc == 0, _debug(r, round1)


@pytest.mark.docker
def test_docker_the_checker_with_a_printing_loop_ends_within_the_timeout_and_a_small_bound(round1):
    r = _r1(round1, "printloop")
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    assert _x(r).get(1, ("", ""))[0] == "124", _debug(r, round1)
    limit = ROUND1_TIMEOUT_S * 1000 + ROUND1_SLACK_MS
    assert r.ms is not None and r.ms < limit, f"took {r.ms} ms, limit {limit}"


@pytest.mark.docker
def test_docker_after_the_first_124_every_other_case_is_t_and_the_check_ends_in_time(round1):
    r = _r1(round1, "spinmany")
    assert r.lines[0] == "C ok", _debug(r, round1)
    assert r.lines[1].startswith("X 1 124"), f"case 1 must be rc 124:\n{_debug(r, round1)}"
    assert r.lines[2:] == [f"X {k} T" for k in range(2, 11)], (
        f"after the first 124 each later case must be exactly `X <k> T`:\n{_debug(r, round1)}"
    )
    assert r.rc == 0, _debug(r, round1)


@pytest.mark.docker
def test_docker_ten_spinning_cases_take_the_case_timeout_plus_a_small_bound(round1):
    r = _r1(round1, "spinmany")
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    limit = ROUND1_TIMEOUT_S * 1000 + ROUND1_SLACK_MS
    assert r.ms is not None and r.ms < limit, (
        f"10 cases that never end took {r.ms} ms (limit {limit} = the case timeout of "
        f"{ROUND1_TIMEOUT_S} s plus {ROUND1_SLACK_MS} ms); a student would wait for each case"
    )


@pytest.mark.docker
def test_docker_the_output_of_an_abandoned_case_never_shows_in_a_later_case(round1):
    r = _r1(round1, "leak")
    x = _x(r)
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    assert x.get(1, ("", ""))[0] == "124", _debug(r, round1)
    for k, word in ((2, "ok a"), (3, "ok b")):
        assert k in x, f"no verdict line for case {k}:\n{_debug(r, round1)}"
        assert x[k] in (("0", word), ("T", "")), f"case {k} shows the output of case 1:\n{x[k]}"
    assert not [ln for ln in r.lines[2:] if "LEAK" in ln], _debug(r, round1)


@pytest.mark.docker
def test_docker_a_class_main_that_is_not_public_runs(round1):
    r = _r1(round1, "nonpublic")
    x = _x(r)
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    assert x.get(1) == ("0", "hi a"), f"`class Main` without public must run:\n{_debug(r, round1)}"
    assert x.get(2) == ("0", "hi b"), _debug(r, round1)


@pytest.mark.docker
def test_docker_static_fields_and_initialisers_start_fresh_in_every_case(round1):
    r = _r1(round1, "statics")
    x = _x(r)
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    for k, arg in ((1, "a"), (2, "b"), (3, "c")):
        assert x.get(k) == ("0", f"init|[{arg}] 1"), (
            f"case {k}: results must equal separate `java Main {arg}` runs:\n{_debug(r, round1)}"
        )


@pytest.mark.docker
def test_docker_the_output_of_a_non_daemon_thread_is_in_its_own_case(round1):
    r = _r1(round1, "threads")
    x = _x(r)
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    assert x.get(1) == ("0", "main a|late a"), f"the late thread was cut off:\n{_debug(r, round1)}"
    assert x.get(2) == ("0", "main b|late b"), _debug(r, round1)
    assert x.get(3) == ("0", "plain c"), (
        f"a thread of case 2 leaked into case 3:\n{_debug(r, round1)}"
    )


@pytest.mark.docker
def test_docker_a_daemon_thread_is_not_waited_for(round1):
    r = _r1(round1, "daemon")
    x = _x(r)
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    assert x.get(1) == ("0", "daemon a"), (
        f"a daemon thread must not hold the case:\n{_debug(r, round1)}"
    )
    assert x.get(2) == ("0", "plain b"), _debug(r, round1)


@pytest.mark.docker
def test_docker_a_non_daemon_thread_that_never_ends_is_rc_124_within_the_time_limit(round1):
    r = _r1(round1, "hang")
    assert r.lines[:1] == ["C ok"], _debug(r, round1)
    assert r.lines[1:] == ["X 1 124 hang", "X 2 T", "X 3 T"] or r.lines[1:] == [
        "X 1 124",
        "X 2 T",
        "X 3 T",
    ], f"a JVM waits for non-daemon threads, so this case never ends (124):\n{_debug(r, round1)}"
    limit = ROUND1_TIMEOUT_S * 1000 + ROUND1_SLACK_MS
    assert r.ms is not None and r.ms < limit, f"took {r.ms} ms, limit {limit}"


@pytest.mark.docker
@pytest.mark.parametrize("mode", list(MODES))
def test_docker_stderr_shows_no_security_manager_warning_after_a_correct_run(java_image, mode):
    r, g = _ok_run(java_image, mode)
    assert r.lines[:1] == ["C ok"], _debug(r, g)
    _no_warning(g.stderr, "\n".join(r.lines))


def _no_warning(stderr: str, stdout: str) -> None:
    for text in (stderr, stdout):
        low = text.lower()
        assert "warning" not in low, f"a warning reached the student:\n{text[-1500:]}"
        assert "securitymanager" not in low and "security manager" not in low, text[-1500:]
        assert "picked up" not in low, text[-1500:]


@pytest.mark.docker
def test_docker_stderr_shows_no_warning_after_system_exit_and_timeouts(java_image, round1):
    r, g = _one(java_image, "root_su", Spec("exit", "exit"))
    assert r.lines[:1] == ["C ok"], _debug(r, g)
    _no_warning(g.stderr, "\n".join(r.lines))
    _no_warning(round1.stderr, "")


@pytest.mark.docker
@pytest.mark.parametrize("name", ["zero", "negative"])
def test_docker_case_timeout_s_below_1_is_a_usage_error(round1, name):
    r = _r1(round1, name)
    assert r.rc == 2, f"--case-timeout-s below 1 must exit 2, got {r.rc}:\n{_debug(r, round1)}"
    assert "C ok" not in r.lines and not _x(r), _debug(r, round1)


@pytest.mark.docker
def test_docker_no_java_process_is_left_after_the_round_1_cases(round1):
    assert all(r.rc is not None for r in round1.runs.values())
    assert round1.java_left is False, "a java process outlived the checker"


# ------------------------------------------------------------------ docker: review round 2 (D245)
#
# The contract these cases add (every earlier case above stays as it is):
#   - `System.exit(n)` or `Runtime.getRuntime().halt(n)`, from any thread of a case, ends that
#     whole case at once: its line is `X <k> 1[ <output before the call>]` (rc 1 whatever n is, as
#     the plain System.exit case above). Nothing the case prints after the call is captured, no
#     `catch` (also of Throwable or SecurityException) and no `finally` can change that, and the
#     threads of the case (executor pools never shut down, spinning or sleeping non-daemon threads)
#     are not waited for: no 124, no `T`.
#   - The cases after it run normally with their own verdicts, and the output of the ended case's
#     threads never shows in them.
#   - The thread scan that collects a case's late threads must not lose a late non-daemon thread
#     when the case has many live daemon threads.

ROUND2_TIMEOUT_S = 3


def _round2_specs() -> list[Spec]:
    cap = f"--case-timeout-s {ROUND2_TIMEOUT_S}"
    return [
        Spec("exit_try", "exit_try", extra=cap, wrap_s=60),
        Spec("exit_pool", "exit_pool", extra=cap, wrap_s=60),
        Spec("exit_thread", "exit_thread", extra=cap, wrap_s=60),
        Spec("exit_live", "exit_live", extra=cap, wrap_s=60),
        Spec("exit_throwable", "exit_throwable", extra=cap, wrap_s=60),
        Spec("manythreads", "manythreads", extra=cap, wrap_s=60),
    ]


@pytest.fixture(scope="module")
def round2(java_image) -> Group:
    return _group(java_image, "root_su", _round2_specs())


def _r2_lines(g: Group, name: str, expected: list[str]) -> None:
    r = _r1(g, name)
    assert r.lines == ["C ok", *expected], f"expected {expected}:\n{_debug(r, g)}"
    assert r.rc == 0, _debug(r, g)


@pytest.mark.docker
def test_docker_system_exit_inside_try_catch_finally_ends_the_case_at_once(round2):
    # `none`: print, System.exit(1) inside try; neither the catch nor the finally may run.
    # `4`: no exit; the finally runs as in a plain `java Main 4`.
    _r2_lines(round2, "exit_try", ["X 1 1 no input", "X 2 0 8|finally"])


@pytest.mark.docker
def test_docker_an_executor_never_shut_down_then_system_exit_0_ends_only_its_case(round2):
    r = _r1(round2, "exit_pool")
    assert "X 1 T" not in r.lines and "X 2 T" not in r.lines, _debug(r, round2)
    _r2_lines(round2, "exit_pool", ["X 1 1 result 2", "X 2 1 result 4", "X 3 1 result 6"])
    assert r.ms is not None and r.ms < ROUND2_TIMEOUT_S * 1000 + ROUND1_SLACK_MS, (
        f"took {r.ms} ms: a case was waited for"
    )


@pytest.mark.docker
def test_docker_system_exit_and_halt_from_a_second_thread_end_the_case_while_main_joins(round2):
    # join: a thread prints and calls System.exit(7), main joins it and would print "main after".
    # halt: the same with Runtime.halt(3). plain: a normal case after them.
    _r2_lines(round2, "exit_thread", ["X 1 1 t exits", "X 2 1 h exits", "X 3 0 plain"])


@pytest.mark.docker
def test_docker_system_exit_does_not_wait_for_live_threads_nor_leak_their_output(round2):
    # spin: a non-daemon thread that never ends is live when main calls System.exit(2): `X 1 1 m`
    #   (not 124). sleeper: a non-daemon thread prints "never" after 300 ms; main calls halt(0):
    #   `X 2 1 m2`. wait: main sleeps 800 ms and prints plain; the dead thread must print nothing.
    r = _r1(round2, "exit_live")
    assert not [ln for ln in r.lines if "never" in ln], _debug(r, round2)
    _r2_lines(round2, "exit_live", ["X 1 1 m", "X 2 1 m2", "X 3 0 plain"])
    assert r.ms is not None and r.ms < ROUND2_TIMEOUT_S * 1000 + ROUND1_SLACK_MS, (
        f"took {r.ms} ms: an exited case was waited for"
    )


@pytest.mark.docker
def test_docker_catching_throwable_or_securityexception_around_system_exit_cannot_continue(round2):
    # throwable: catch (Throwable) around System.exit(5), then "after". security: catch
    # (SecurityException) with a finally around System.exit(0). halt: catch + finally around halt.
    _r2_lines(
        round2,
        "exit_throwable",
        ["X 1 1 a", "X 2 1 b", "X 3 1 c", "X 4 0 plain"],
    )


@pytest.mark.docker
def test_docker_a_late_non_daemon_thread_is_captured_among_70_live_daemon_threads(round2):
    _r2_lines(round2, "manythreads", ["X 1 0 main go|late go", "X 2 0 plain x"])


@pytest.mark.docker
def test_docker_no_java_process_is_left_after_the_round_2_cases(round2):
    assert all(r.rc is not None for r in round2.runs.values())
    assert round2.java_left is False, "a java process outlived the checker"
    _no_warning(round2.stderr, "")


# ------------------------------------------------------------------ docker: review round 3 (D245)
#
# The contract these cases add (every earlier case above stays as it is):
#   - Virtual threads and ForkJoinPool common-pool workers (spec section 7, labs 13 and 14) belong
#     to the case that runs them: what they print is in that case's `X` line (any order between
#     parallel tasks), and the output of one case never shows in the next.
#   - `System.exit(n)` from a virtual thread ends its case like any other thread: `X <k> 1[ <output
#     before the call>]`, nothing after the call is captured, the next case runs normally.
#   - A thread that calls `System.exit` in a `catch (Throwable)` loop cannot stop the checker:
#     every case has its verdict, the checker exits 0 and leaves no /tmp/lfjc* folder behind.

ROUND3_TIMEOUT_S = 5


def _round3_specs() -> list[Spec]:
    cap = f"--case-timeout-s {ROUND3_TIMEOUT_S}"
    return [
        Spec("vt_basic", "vt_basic", extra=cap, wrap_s=60),
        Spec("vt_exit", "vt_exit", extra=cap, wrap_s=60),
        Spec("par_stream", "par_stream", extra=cap, wrap_s=60),
        Spec("spin_exit", "spin_exit", extra=cap, wrap_s=60),
    ]


@pytest.fixture(scope="module")
def round3(java_image) -> Group:
    return _group(java_image, "root_su", _round3_specs())


def _r3_case(g: Group, name: str, k: int) -> tuple[str, list[str]]:
    r = _r1(g, name)
    assert r.lines[:1] == ["C ok"], _debug(r, g)
    x = _x(r)
    assert k in x, f"no verdict line for case {k}:\n{_debug(r, g)}"
    rc, out = x[k]
    return rc, out.split("|") if out else []


@pytest.mark.docker
def test_docker_a_virtual_thread_print_then_join_then_main_print_are_both_in_the_case(round3):
    rc, out = _r3_case(round3, "vt_basic", 1)
    assert (rc, out) == ("0", ["vt hello", "main done"]), (rc, out, round3.stdout[-800:])


@pytest.mark.docker
def test_docker_a_virtual_thread_per_task_executor_closed_then_done_has_all_four_lines(round3):
    rc, out = _r3_case(round3, "vt_basic", 2)
    assert rc == "0", (rc, out)
    assert sorted(out[:3]) == ["task 1", "task 2", "task 3"] and out[3:] == ["done"], out


@pytest.mark.docker
def test_docker_a_common_pool_submit_print_and_the_main_print_are_both_in_the_case(round3):
    rc, out = _r3_case(round3, "vt_basic", 3)
    assert (rc, out) == ("0", ["in common pool", "main"]), (rc, out)
    assert _r3_case(round3, "vt_basic", 4) == ("0", ["plain"])


@pytest.mark.docker
def test_docker_system_exit_from_a_virtual_thread_ends_its_case_with_rc_1(round3):
    r = _r1(round3, "vt_exit")
    rc, out = _r3_case(round3, "vt_exit", 1)
    assert (rc, out) == ("1", ["vt before"]), f"{(rc, out)}\n{_debug(r, round3)}"
    joined = "\n".join(r.lines)
    assert "vt after" not in joined and "main after" not in joined, _debug(r, round3)
    assert r.rc == 0, _debug(r, round3)


@pytest.mark.docker
def test_docker_the_cases_after_a_virtual_thread_system_exit_run_normally(round3):
    assert _r3_case(round3, "vt_exit", 2) == ("0", ["plain next"])
    assert _r3_case(round3, "vt_exit", 3) == ("0", ["plain last"])


@pytest.mark.docker
def test_docker_a_parallel_stream_foreach_prints_all_six_lines_in_its_case(round3):
    rc, out = _r3_case(round3, "par_stream", 1)
    assert rc == "0", (rc, out)
    assert sorted(out) == [f"i{i}" for i in range(6)], out


@pytest.mark.docker
def test_docker_the_case_after_a_parallel_stream_has_none_of_its_output(round3):
    r = _r1(round3, "par_stream")
    rc, out = _r3_case(round3, "par_stream", 2)
    assert (rc, out) == ("0", ["next case"]), f"{(rc, out)}\n{_debug(r, round3)}"


@pytest.mark.docker
def test_docker_a_thread_looping_on_system_exit_in_catch_throwable_cannot_stop_the_checker(round3):
    r = _r1(round3, "spin_exit")
    x = _x(r)
    assert sorted(x) == [1, 2, 3], f"a verdict is missing:\n{_debug(r, round3)}"
    assert x[1][0] == "1", _debug(r, round3)
    assert x[2] == ("0", "plain b") and x[3] == ("0", "plain c"), _debug(r, round3)
    assert r.rc == 0, f"the checker exited {r.rc}\n{_debug(r, round3)}"
    assert r.ms is not None and r.ms < ROUND3_TIMEOUT_S * 1000 + ROUND1_SLACK_MS, r.ms


@pytest.mark.docker
def test_docker_no_lfjc_folder_and_no_java_process_is_left_after_the_round_3_cases(round3):
    assert all(r.rc is not None for r in round3.runs.values())
    assert round3.java_left is False, "a java process outlived the checker"
    assert round3.tmp_left == [], f"left in /tmp: {round3.tmp_left}"
    _no_warning(round3.stderr, "")


# ------------------------------------------------------------------ docker: review round 4 (D245)
#
# The contract these cases add (every earlier case above stays as it is):
#   - `CompletableFuture.orTimeout`, `completeOnTimeout` and `delayedExecutor` (spec section 7,
#     lab 13) print their lines in every case, as in case 1: the JDK's shared delay-scheduler
#     thread is created by whichever case uses it first and must not lose its output in later
#     cases. This holds when the first use is in case 1 and when it is in case 2.

ROUND4_TIMEOUT_S = 5

DELAY_OUT = {
    "ortimeout": ["orTimeout fired TimeoutException", "main done"],
    "complete": ["completeOnTimeout dflt", "main done"],
    "delayed": ["delayed run", "main done"],
    "plain": ["plain"],
}


def _round4_specs() -> list[Spec]:
    cap = f"--case-timeout-s {ROUND4_TIMEOUT_S}"
    names = ["ortimeout", "complete", "delayed", "late_a", "late_b", "late_c"]
    return [Spec(f"delay_{n}", "delay", cases=f"{n}.txt", extra=cap, wrap_s=60) for n in names]


@pytest.fixture(scope="module")
def round4(java_image) -> Group:
    return _group(java_image, "root_su", _round4_specs())


def _r4_check(g: Group, name: str, modes: list[str]) -> None:
    r = _r1(g, name)
    assert r.lines[:1] == ["C ok"], _debug(r, g)
    x = _x(r)
    got = {k: (rc, out.split("|") if out else []) for k, (rc, out) in x.items()}
    want = {k: ("0", DELAY_OUT[m]) for k, m in enumerate(modes, 1)}
    assert got == want, f"{name}:\nwanted {want}\ngot    {got}\n{_debug(r, g)}"
    assert r.rc == 0, _debug(r, g)


@pytest.mark.docker
@pytest.mark.parametrize("api", ["ortimeout", "complete", "delayed"])
def test_docker_the_delay_scheduler_apis_print_in_cases_1_2_and_3_alike(round4, api):
    _r4_check(round4, f"delay_{api}", [api, api, api])


@pytest.mark.docker
def test_docker_the_delay_scheduler_first_used_in_case_2_still_prints_in_cases_2_3_and_4_a(round4):
    _r4_check(round4, "delay_late_a", ["plain", "ortimeout", "complete", "delayed"])


@pytest.mark.docker
def test_docker_the_delay_scheduler_first_used_in_case_2_still_prints_in_cases_2_3_and_4_b(round4):
    _r4_check(round4, "delay_late_b", ["plain", "delayed", "ortimeout", "complete"])


@pytest.mark.docker
def test_docker_the_delay_scheduler_first_used_in_case_2_still_prints_in_cases_2_3_and_4_c(round4):
    _r4_check(round4, "delay_late_c", ["plain", "complete", "delayed", "ortimeout"])


@pytest.mark.docker
def test_docker_no_lfjc_folder_and_no_java_process_is_left_after_the_round_4_cases(round4):
    assert all(r.rc is not None for r in round4.runs.values())
    assert round4.java_left is False, "a java process outlived the checker"
    assert round4.tmp_left == [], f"left in /tmp: {round4.tmp_left}"
    _no_warning(round4.stderr, "")
