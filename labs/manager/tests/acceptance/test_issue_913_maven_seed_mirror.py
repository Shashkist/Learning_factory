"""Exam for #913 (and #882): the java image's Maven seed tries a mirror, time-bounded (D252).

Main CI run 48448755289 failed in `image-java`: the Maven seed step ran 1577 s and ended with
HTTP 429 from repo.maven.apache.org (the failure is cached in the local repository, so Maven
never retries it). #882 is the same step hanging until the job limit with no log (`-q`).

Static cases (no Docker) read labs/images/java/Dockerfile, settings.xml and ci.yml.
The shell cases extract the seed RUN instruction, point /opt/m2 and /tmp/seed at a scratch
directory, put a stub `mvn` and a stub `timeout` first on PATH and run it with `sh`. They check
what Maven is asked to do (which source, in which order, with which settings and bound) and that
the step exits non-zero when every source failed. They skip when `sh` is missing.

Docker cases (`@pytest.mark.docker`, CI only) build the image and check the result: /opt/m2 records
repository id `central` (so the offline student build resolves), nothing of the seed settings or
the mirror host is left behind, and /tmp/seed is gone.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO_ROOT = next(p for p in HERE.parents if (p / "labs").is_dir() and (p / ".github").is_dir())
JAVA_DIR = REPO_ROOT / "labs" / "images" / "java"
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
EXAM_TAG = "lf-lab-java:exam"
# D250 amendment 1 (#885): attempt 1 capped at 540 s; only a timeout is retried, once, at 300 s.
BUILD_CAPS = (540, 300)

DEFAULT_MIRROR = "https://maven-central.storage-download.googleapis.com/maven2/"
CENTRAL = "https://repo.maven.apache.org/maven2/"


# ------------------------------------------------------------------ static helpers


def _read(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(REPO_ROOT)} is missing"
    return path.read_text(encoding="utf-8")


def _logical_lines() -> list[str]:
    """Dockerfile instructions with backslash continuations joined by one space."""
    text = re.sub(r"\\[ \t]*\r?\n", " ", _read(JAVA_DIR / "Dockerfile"))
    stripped = (ln.strip() for ln in text.splitlines())
    return [ln for ln in stripped if ln and not ln.startswith("#")]


def _seed_run() -> str:
    """The RUN instruction (without the `RUN ` word) that seeds /opt/m2 through Maven."""
    runs = [ln for ln in _logical_lines() if re.match(r"RUN\s", ln) and "go-offline" in ln]
    assert len(runs) == 1, f"expected exactly one RUN with dependency:go-offline, got {len(runs)}"
    return re.sub(r"^RUN\s+", "", runs[0])


def _mvn_positions(run: str) -> list[int]:
    return [m.start() for m in re.finditer(r"(?<![\w./$-])mvn(?=\s)", run)]


def _parse_bound(tokens: list[str]) -> tuple[str | None, str | None, str | None, list[str]]:
    """Parse `timeout` arguments: (kill-after, signal, duration, command and its arguments)."""
    kill = sig = None
    i = 0
    while i < len(tokens) and tokens[i].startswith("-"):
        t = tokens[i]
        if t in ("-k", "--kill-after") and i + 1 < len(tokens):
            kill, i = tokens[i + 1], i + 2
        elif t in ("-s", "--signal") and i + 1 < len(tokens):
            sig, i = tokens[i + 1], i + 2
        elif t.startswith("--kill-after="):
            kill, i = t.split("=", 1)[1], i + 1
        elif t.startswith("--signal="):
            sig, i = t.split("=", 1)[1], i + 1
        elif re.fullmatch(r"-k\d+[smhd]?", t):
            kill, i = t[2:], i + 1
        elif re.fullmatch(r"-s[A-Za-z0-9]+", t):
            sig, i = t[2:], i + 1
        else:
            i += 1
    duration = tokens[i] if i < len(tokens) else None
    return kill, sig, duration, tokens[i + 1 :]


def _assert_bound(tokens: list[str], where: str) -> None:
    kill, sig, duration, rest = _parse_bound(tokens)
    assert rest and rest[0] == "mvn", f"{where}: timeout does not directly wrap mvn: {tokens}"
    assert kill in ("10", "10s"), f"{where}: timeout needs -k 10 (kill 10 s after QUIT), got {kill}"
    assert sig in ("QUIT", "SIGQUIT"), f"{where}: timeout must send QUIT (thread dump), got {sig}"
    assert duration in ("240", "240s"), f"{where}: the bound must be 240 s, got {duration}"


# ------------------------------------------------------------------ static: the Dockerfile


def test_dockerfile_declares_maven_mirrors_with_the_google_central_copy_as_default():
    args = [ln for ln in _logical_lines() if re.match(r"ARG\s+MAVEN_MIRRORS\b", ln)]
    assert len(args) == 1, "the Dockerfile needs exactly one `ARG MAVEN_MIRRORS`"
    m = re.fullmatch(r"ARG\s+MAVEN_MIRRORS=(?P<q>[\"']?)(?P<v>[^\"']*)(?P=q)", args[0])
    assert m, f"ARG MAVEN_MIRRORS needs a default value, got {args[0]!r}"
    assert m.group("v") == DEFAULT_MIRROR, f"default is {m.group('v')!r}, want {DEFAULT_MIRROR!r}"


def test_the_mirror_host_is_only_in_the_arg_default_not_in_env_or_copied_files():
    lines = _logical_lines()
    holders = [ln for ln in lines if "googleapis" in ln]
    assert len(holders) == 1 and holders[0].startswith("ARG MAVEN_MIRRORS"), holders
    assert not [ln for ln in lines if re.match(r"ENV\s", ln) and "MAVEN" in ln.upper()], (
        "MAVEN_MIRRORS must stay a build argument, not an ENV that ends up in the image"
    )


def test_the_seed_loops_over_the_mirrors_and_tries_maven_central_last():
    run = _seed_run()
    ref = re.search(r"\$\{?MAVEN_MIRRORS\b", run)
    assert ref, "the seed step never reads $MAVEN_MIRRORS"
    assert re.search(r"\b(for|while)\b", run), "the seed step has no loop over the sources"
    assert run.count(CENTRAL) == 1, f"{CENTRAL} must appear exactly once in the seed step"
    assert ref.start() < run.index(CENTRAL), "Maven Central must come after the mirrors"


def test_each_attempt_uses_a_throwaway_settings_file_with_one_mirror_id_central():
    run = _seed_run()
    assert re.search(r"<id>\s*central\s*</id>", run), "the generated mirror id must be `central`"
    assert re.search(r"<mirrorOf>\s*central\s*</mirrorOf>", run), "mirrorOf must be `central`"
    assert "<mirror>" in run and "</mirror>" in run
    assert re.search(r"/tmp/seed/\S*settings\S*\.xml|/tmp/seed/\S+\.xml", run), (
        "the settings file must be written under /tmp/seed"
    )
    for pos in _mvn_positions(run):
        rest = run[pos:]
        assert re.search(r"(?:^|\s)(?:-s|--settings)[ =]\S*/tmp/seed/", rest[:600]) or re.search(
            r"(?:^|\s)(?:-s|--settings)[ =]\$", rest[:600]
        ), "mvn is not given the throwaway settings file (-s)"


def test_every_mvn_of_the_seed_is_bounded_by_timeout_k10_sigquit_240():
    run = _seed_run()
    positions = _mvn_positions(run)
    assert positions, "no mvn in the seed step"
    for pos in positions:
        before = run[:pos]
        at = before.rfind("timeout")
        assert at >= 0, "mvn is not wrapped in `timeout`"
        between = before[at + len("timeout") :].split()
        assert not [t for t in between if t in (";", "&&", "||", "|", "do", "then")], between
        _assert_bound(between + ["mvn"], "seed mvn")


def test_the_seed_mvn_logs_with_ntp_not_quiet_and_keeps_its_goals():
    run = _seed_run()
    for pos in _mvn_positions(run):
        call = run[pos:]
        call = re.split(r"(?:^|\s)(?:&&|\|\|)\s|;(?:\s|$)|\sdone\b", call, maxsplit=1)[0]
        tokens = call.split()
        assert "-q" not in tokens and "--quiet" not in tokens, "-q hides the stop point (#882)"
        assert "-ntp" in tokens or "--no-transfer-progress" in tokens, "-ntp is missing"
        assert "package" in tokens and "dependency:go-offline" in tokens, tokens
        assert any(t.startswith("-Dmaven.repo.local=") and t.endswith("/opt/m2") for t in tokens)


def test_opt_m2_is_emptied_at_the_start_of_each_attempt():
    run = _seed_run()
    loop = re.search(r"\b(for|while)\b", run)
    assert loop, "no loop over the sources"
    first_mvn = _mvn_positions(run)[0]
    between = run[loop.start() : first_mvn]
    empties = r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+[^;&|]*?/opt/m2|\bfind\s+/opt/m2\b"
    assert re.search(empties, between), (
        "nothing empties /opt/m2 between the loop start and mvn: a cached failure would poison "
        "the next attempt"
    )


def test_the_step_does_not_swallow_a_failure_of_every_attempt():
    run = _seed_run()
    assert not re.search(r"\|\|\s*(true|:)(\s|;|$)", run), "`|| true` hides a failed seed"
    assert not re.search(r"\bset\s+\+e\b", run), "`set +e` hides a failed seed"


def test_the_seed_step_still_cleans_up_and_makes_m2_read_only():
    run = _seed_run()
    last_mvn = _mvn_positions(run)[-1]
    tail = run[last_mvn:]
    assert re.search(r"chmod\s+-R\s+a-w\s+/opt/m2", tail), "/opt/m2 is not made read-only after"
    assert re.search(r"rm\s+-rf\s+/tmp/seed\s*$", run.strip()), (
        "the step must end by removing /tmp/seed (sources and the seed settings)"
    )
    assert run.index("chmod -R a-w") > last_mvn


def test_the_settings_files_in_the_image_are_unchanged_offline_and_without_a_mirror():
    text = _read(JAVA_DIR / "settings.xml")
    assert re.search(r"<offline>\s*true\s*</offline>", text)
    assert re.search(r"<localRepository>\s*/opt/m2\s*</localRepository>", text)
    assert "<mirror" not in text and "googleapis" not in text, "settings.xml must carry no mirror"
    copies = [ln for ln in _logical_lines() if re.match(r"COPY\s", ln) and "settings" in ln]
    dests = sorted(ln.split()[-1] for ln in copies)
    assert dests == [
        "/etc/maven/settings.xml",
        "/etc/skel/.m2/settings.xml",
        "/home/student/.m2/settings.xml",
    ], dests
    assert all(re.search(r"\bsettings\.xml\b", ln.split()[-2]) for ln in copies), copies


def test_ci_passes_no_maven_mirrors_build_argument_anywhere():
    ci = _read(CI)
    assert "MAVEN_MIRRORS" not in ci, "ci.yml must rely on the Dockerfile default (D252)"
    yaml = pytest.importorskip("yaml")
    steps = ((yaml.safe_load(ci).get("jobs") or {}).get("image-java") or {}).get("steps") or []
    builds = [str(s.get("run", "")) for s in steps if "docker build" in str(s.get("run", ""))]
    assert builds, "image-java has no docker build step"
    assert "labs/images/java" in builds[0] and "--build-arg APT_MIRRORS=" in builds[0]


# ------------------------------------------------------------------ shell cases (stubbed mvn)

STUB_MVN = r"""#!/bin/sh
d="$STUB_DIR"
n=$(cat "$d/count" 2>/dev/null || echo 0)
n=$((n + 1))
echo "$n" > "$d/count"
settings=""
prev=""
for a in "$@"; do
  case "$prev" in -s|--settings) settings="$a" ;; esac
  case "$a" in --settings=*) settings="${a#--settings=}" ;; esac
  prev="$a"
done
entries=$(ls -A "$STUB_M2" 2>/dev/null | wc -l | tr -d ' ')
url=""; id=""; of=""; nm=0
if [ -n "$settings" ] && [ -f "$settings" ]; then
  cp "$settings" "$d/settings-$n.xml"
  flat=$(tr -d '\n\r ' < "$settings")
  url=$(printf '%s' "$flat" | grep -o '<url>[^<]*</url>' | head -n1 | sed 's/<[^>]*>//g')
  id=$(printf '%s' "$flat" | grep -o '<id>[^<]*</id>' | head -n1 | sed 's/<[^>]*>//g')
  of=$(printf '%s' "$flat" | grep -o '<mirrorOf>[^<]*</mirrorOf>' | head -n1 | sed 's/<[^>]*>//g')
  nm=$(printf '%s' "$flat" | grep -o '<mirror>' | wc -l | tr -d ' ')
fi
[ -n "$url" ] || url="https://repo.maven.apache.org/maven2/"
printf '%s|%s|%s|%s|%s|%s|%s|%s\n' "$n" "$url" "$id" "$of" "$nm" "$settings" "$entries" "$*" \
  >> "$d/mvn.log"
mkdir -p "$STUB_M2"
echo "attempt $n" > "$STUB_M2/attempt-$n"
case "$url" in
  *"$STUB_OK"*) [ -n "$STUB_OK" ] && exit 0 ;;
esac
echo "stub mvn: simulated failure for $url" >&2
exit 1
"""

STUB_TIMEOUT = r"""#!/bin/sh
echo "$*" >> "$STUB_DIR/timeout.log"
while [ $# -gt 0 ]; do
  case "$1" in
    -k|-s) shift 2 ;;
    -*) shift ;;
    *) break ;;
  esac
done
shift
exec "$@"
"""


class SeedRun:
    def __init__(self, rc, out, calls, timeouts, seed, m2, readonly, settings):
        self.rc, self.out, self.calls, self.timeouts = rc, out, calls, timeouts
        self.seed, self.m2, self.readonly, self.settings = seed, m2, readonly, settings

    @property
    def urls(self) -> list[str]:
        return [c["url"] for c in self.calls]


def _run_seed(tmp_path: Path, mirrors: str, ok: str) -> SeedRun:
    sh = shutil.which("sh")
    if not sh:
        pytest.skip("no `sh` on PATH")
    run = _seed_run()
    box = tmp_path / "box"
    seed, m2 = box / "tmp" / "seed", box / "opt" / "m2"
    bindir, state = box / "bin", box / "state"
    for d in (seed, bindir, state):
        d.mkdir(parents=True)
    (seed / "pom.xml").write_text("<project/>\n", encoding="utf-8", newline="\n")
    for name, body in (("mvn", STUB_MVN), ("timeout", STUB_TIMEOUT)):
        p = bindir / name
        p.write_text(body, encoding="utf-8", newline="\n")
        p.chmod(0o755)
    where = {"/opt/m2": m2.as_posix(), "/tmp/seed": seed.as_posix()}
    script = re.sub(r"/opt/m2\b|/tmp/seed\b", lambda m: where[m.group(0)], run)
    env = dict(os.environ)
    env.update(
        PATH=f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
        STUB_DIR=state.as_posix(),
        STUB_M2=m2.as_posix(),
        STUB_OK=ok,
        MAVEN_MIRRORS=mirrors,
    )
    try:
        res = subprocess.run(
            [sh, "-c", script], env=env, cwd=box, capture_output=True, timeout=120
        )
        calls = []
        log = state / "mvn.log"
        for ln in log.read_text(encoding="utf-8").splitlines() if log.exists() else []:
            n, url, ident, of, nm, settings, entries, args = ln.split("|", 7)
            calls.append(
                dict(n=int(n), url=url, id=ident, mirror_of=of, mirrors=int(nm),
                     settings=settings, entries=int(entries), args=args.split())
            )
        tlog = state / "timeout.log"
        timeouts = tlog.read_text(encoding="utf-8").splitlines() if tlog.exists() else []
        readonly = (
            m2.exists()
            and os.name != "nt"
            and all(not (p.stat().st_mode & 0o222) for p in [m2, *m2.rglob("*")])
        )
        settings_copies = {
            int(p.stem.split("-")[1]): p.read_text(encoding="utf-8")
            for p in state.glob("settings-*.xml")
        }
        return SeedRun(
            res.returncode,
            res.stdout.decode(errors="replace") + res.stderr.decode(errors="replace"),
            calls, timeouts, seed, m2, readonly, settings_copies,
        )
    finally:
        for p in [m2, *m2.rglob("*")] if m2.exists() else []:
            p.chmod(0o755 if p.is_dir() else 0o644)


def _assert_attempts_are_well_formed(r: SeedRun) -> None:
    assert r.calls, f"mvn was never run:\n{r.out}"
    assert len(r.timeouts) == len(r.calls), (
        f"{len(r.calls)} mvn runs but {len(r.timeouts)} went through `timeout`"
    )
    for line in r.timeouts:
        _assert_bound(line.split(), "attempt")
    seed_prefix = r.seed.as_posix()
    for c in r.calls:
        assert "-q" not in c["args"] and "--quiet" not in c["args"], c["args"]
        assert "-ntp" in c["args"] or "--no-transfer-progress" in c["args"], c["args"]
        assert "package" in c["args"] and "dependency:go-offline" in c["args"], c["args"]
        assert c["id"] == "central" and c["mirror_of"] == "central", (
            f"attempt {c['n']}: the mirror id/mirrorOf must both be `central`, got "
            f"id={c['id']!r} mirrorOf={c['mirror_of']!r} (settings {c['settings']!r})"
        )
        assert c["mirrors"] == 1, f"attempt {c['n']}: the settings must hold one <mirror>"
        assert c["settings"].startswith(seed_prefix + "/"), (
            f"attempt {c['n']}: settings file {c['settings']!r} is not under /tmp/seed"
        )
        assert c["entries"] == 0, f"attempt {c['n']} started with a non-empty /opt/m2"


MIRROR_A = "https://mirror-a.example/maven2/"
MIRROR_B = "https://mirror-b.example/maven2/"


def test_shell_a_failing_first_mirror_falls_through_to_the_second_and_stops_there(tmp_path):
    r = _run_seed(tmp_path, f"{MIRROR_A} {MIRROR_B}", ok="mirror-b")
    assert r.rc == 0, f"the step must succeed once the second source works:\n{r.out}"
    assert r.urls == [MIRROR_A, MIRROR_B], f"sources tried: {r.urls}"
    _assert_attempts_are_well_formed(r)
    # The cache of the failed attempt must not be in the finished repository.
    assert sorted(p.name for p in r.m2.iterdir()) == ["attempt-2"], list(r.m2.iterdir())
    assert not r.seed.exists(), "/tmp/seed (sources and seed settings) must be removed"
    if os.name != "nt":
        assert r.readonly, "/opt/m2 must be read-only after the seed"


def test_shell_when_every_source_fails_the_mirrors_come_first_then_central_and_the_step_fails(
    tmp_path,
):
    r = _run_seed(tmp_path, f"{MIRROR_A} {MIRROR_B}", ok="")
    assert r.rc != 0, f"the RUN must fail when every attempt failed:\n{r.out}"
    assert r.urls == [MIRROR_A, MIRROR_B, CENTRAL], f"sources tried: {r.urls}"
    _assert_attempts_are_well_formed(r)


def test_shell_central_is_the_last_resort_and_works_when_the_mirrors_are_down(tmp_path):
    r = _run_seed(tmp_path, f"{MIRROR_A} {MIRROR_B}", ok="repo.maven.apache.org")
    assert r.rc == 0, r.out
    assert r.urls == [MIRROR_A, MIRROR_B, CENTRAL], r.urls
    _assert_attempts_are_well_formed(r)


def test_shell_an_empty_maven_mirrors_tries_maven_central_only(tmp_path):
    r = _run_seed(tmp_path, "", ok="repo.maven.apache.org")
    assert r.rc == 0, r.out
    assert r.urls == [CENTRAL], f"sources tried: {r.urls}"
    _assert_attempts_are_well_formed(r)
    failing = _run_seed(tmp_path / "fail", "", ok="")
    assert failing.rc != 0 and failing.urls == [CENTRAL], failing.urls


def test_shell_the_dockerfile_default_mirror_is_tried_before_maven_central(tmp_path):
    args = [ln for ln in _logical_lines() if re.match(r"ARG\s+MAVEN_MIRRORS=", ln)]
    assert args, "no `ARG MAVEN_MIRRORS=<default>` in the Dockerfile"
    default = args[0].split("=", 1)[1].strip("\"'")
    r = _run_seed(tmp_path, default, ok="repo.maven.apache.org")
    assert r.rc == 0, r.out
    assert r.urls == [DEFAULT_MIRROR, CENTRAL], f"sources tried: {r.urls}"
    _assert_attempts_are_well_formed(r)


# ------------------------------------------------------------------ docker helpers

_BUILT: dict[str, object] = {}


def _text(b: bytes) -> str:
    return b.decode("utf-8", errors="replace")


def _build_java_image() -> str:
    env = os.environ.get("LF_LAB_JAVA_IMAGE")
    if env:
        return env
    if "tag" in _BUILT:
        return str(_BUILT["tag"])
    if "error" in _BUILT:
        raise AssertionError(str(_BUILT["error"]))
    cmd = ["docker", "build", "-t", EXAM_TAG]
    mirrors = os.environ.get("LF_APT_MIRRORS")
    if mirrors:
        cmd += ["--build-arg", f"APT_MIRRORS={mirrors}"]
    cmd.append(str(JAVA_DIR))
    started = time.monotonic()
    reasons: list[str] = []
    for attempt, cap in enumerate(BUILD_CAPS, start=1):
        try:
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
        f"caps {BUILD_CAPS[0]} s, then {BUILD_CAPS[1]} s after a timeout); " + "; ".join(reasons)
    )
    raise AssertionError(_BUILT["error"])


@pytest.fixture(scope="module")
def java_image() -> str:
    return _build_java_image()


def _sh(image: str, script: str, user: str = "student"):
    return subprocess.run(
        ["docker", "run", "--rm", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
         "--entrypoint", "sh", "-u", user, image, "-c", script],
        capture_output=True, timeout=300,
    )


def _ok(res, what: str) -> str:
    assert res.returncode == 0, f"{what} failed (exit {res.returncode}):\n{_text(res.stdout)}\n" + (
        _text(res.stderr)
    )
    return _text(res.stdout)


# ------------------------------------------------------------------ docker cases


@pytest.mark.docker
def test_docker_m2_holds_the_compiler_plugin_and_records_repository_id_central(java_image):
    d = "/opt/m2/org/apache/maven/plugins/maven-compiler-plugin/3.11.0"
    out = _ok(_sh(java_image, f"ls {d}; echo ---; cat {d}/_remote.repositories"), "compiler plugin")
    listing, _, remote = out.partition("---")
    assert "maven-compiler-plugin-3.11.0.jar" in listing and "maven-compiler-plugin-3.11.0.pom" in (
        listing
    ), listing
    ids = re.findall(r">([^=\s]*)=", remote)
    assert ids and set(ids) == {"central"}, f"_remote.repositories names {set(ids)}: {remote}"


@pytest.mark.docker
def test_docker_every_artifact_in_m2_was_recorded_against_central(java_image):
    script = (
        "n=$(find /opt/m2 -name _remote.repositories | wc -l); echo COUNT=$n; "
        "find /opt/m2 -name _remote.repositories -exec cat {} + | grep -v '^#' | "
        "grep -v '>central=' || true"
    )
    out = _ok(_sh(java_image, script), "_remote.repositories")
    lines = out.strip().splitlines()
    assert int(re.search(r"COUNT=(\d+)", lines[0]).group(1)) > 50, lines[0]
    assert lines[1:] == [], f"entries not recorded against `central`: {lines[1:6]}"


@pytest.mark.docker
def test_docker_no_mirror_host_in_the_maven_settings_and_the_settings_are_the_repo_files(
    java_image,
):
    script = (
        "grep -rIl googleapis /etc/maven /home/student/.m2 /etc/skel/.m2 2>/dev/null; echo END"
    )
    assert _ok(_sh(java_image, script), "grep googleapis").strip() == "END"
    want = (JAVA_DIR / "settings.xml").read_bytes().replace(b"\r\n", b"\n")
    for path in ("/etc/maven/settings.xml", "/home/student/.m2/settings.xml",
                 "/etc/skel/.m2/settings.xml"):
        res = _sh(java_image, f"cat {path}")
        assert res.returncode == 0, path
        assert res.stdout.replace(b"\r\n", b"\n") == want, f"{path} differs from settings.xml"


@pytest.mark.docker
def test_docker_the_seed_directory_and_its_settings_are_gone(java_image):
    out = _ok(
        _sh(
            java_image,
            "test ! -e /tmp/seed && echo GONE; "
            "grep -rIl googleapis /tmp /home /etc 2>/dev/null; echo END",
        ),
        "seed leftovers",
    )
    assert out.split() == ["GONE", "END"], out
