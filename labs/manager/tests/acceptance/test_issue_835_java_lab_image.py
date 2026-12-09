"""Exam for #835: the Java lab image (lf-lab-java) and its CI job (spec P4, plan task 5).

Static cases (no Docker, run everywhere) read files:
  - labs/images/java/{Dockerfile,settings.xml,m2-seed/pom.xml}
  - .github/workflows/ci.yml, job `image-java` (built, checked, pushed like `image-term`)
  - labs/deploy/deploy.sh (pulls lf-lab-java:latest next to lf-lab-term)

Docker cases (`@pytest.mark.docker`, run in CI's docker shards) build the image (or use
$LF_LAB_JAVA_IMAGE) and run it with production-like flags: `--cap-drop ALL`, no-new-privileges,
`-u student`, swap equal to memory. They check behaviour, not file text:
  - same base and `student` (uid 1001) as term; `java -version` is 21; javac and jshell work
  - `/opt/m2` holds pinned JUnit 5, H2, Hibernate 6 and a logger, and student cannot write to it
  - `mvn -o -q test` (and `mvn -q test`, settings.xml is offline) passes on the two-class sample
    in `java_sample/` (one JUnit 5 test, one H2 + Hibernate entity) inside
    `--memory 512m --cpus 1 --network none`
  - the JVM defaults are serial GC with a heap that fits 384 MB; hello world runs in under 2 s
    at `--memory 384m`

Timing choice: the 2 s limit is measured INSIDE the container with `date +%s%N` around
`java Hello` (Hello is compiled first), so Docker start time and the exam's own subprocess
overhead are not counted.

Sample versions are not pinned here: the exam reads the JUnit 5, H2 and Hibernate versions out of
the jar names under /opt/m2, so the image owner may choose them. Everything the sample needs
must already be in /opt/m2 (compiler, surefire and its JUnit platform provider included).
"""

from __future__ import annotations

import io
import os
import re
import subprocess
import tarfile
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO_ROOT = next(p for p in HERE.parents if (p / "labs").is_dir() and (p / ".github").is_dir())
JAVA_DIR = REPO_ROOT / "labs" / "images" / "java"
TERM_DOCKERFILE = REPO_ROOT / "labs" / "images" / "term" / "Dockerfile"
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
DEPLOY = REPO_ROOT / "labs" / "deploy" / "deploy.sh"
SAMPLE = HERE / "java_sample"
JOB = "image-java"
IMAGE_REPO = "ghcr.io/shashkist/lf-lab-java"
EXAM_TAG = "lf-lab-java:exam"
# D250 amendment 1 (#885): attempt 1 capped at 540 s; only a timeout is retried, once, at 300 s
# (at most 840 s in total); a non-zero exit fails the fixture at once.
BUILD_CAPS = (540, 300)


# ------------------------------------------------------------------ static helpers


def _read(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(REPO_ROOT)} is missing"
    return path.read_text(encoding="utf-8")


def _dockerfile() -> str:
    return _read(JAVA_DIR / "Dockerfile")


def _logical(text: str) -> str:
    return re.sub(r"\\\r?\n", " ", text)


def _jobs() -> dict:
    yaml = pytest.importorskip("yaml")
    jobs = (yaml.safe_load(_read(CI)) or {}).get("jobs") or {}
    assert jobs, "no jobs in ci.yml"
    return jobs


def _job() -> dict:
    jobs = _jobs()
    assert JOB in jobs, f"ci.yml has no job {JOB}"
    return jobs[JOB]


def _steps() -> list[dict]:
    steps = _job().get("steps") or []
    assert steps, f"{JOB} has no steps"
    return steps


def _run(step: dict) -> str:
    return str(step.get("run", ""))


def _needs(job: dict) -> list[str]:
    n = job.get("needs") or []
    return [n] if isinstance(n, str) else list(n)


def _first_from(text: str) -> str:
    froms = re.findall(r"^\s*FROM\s+(?:--\S+\s+)*(\S+)", text, flags=re.I | re.M)
    assert froms, "no FROM line"
    return froms[0]


def _push_steps() -> list[tuple[dict, list[str]]]:
    out = []
    for s in _steps():
        lines = [ln for ln in _run(s).splitlines() if re.search(r"docker push", ln)]
        if lines:
            out.append((s, lines))
    return out


# ------------------------------------------------------------------ static: image files


def test_the_image_folder_has_dockerfile_settings_and_m2_seed():
    for rel in ("Dockerfile", "settings.xml", "m2-seed/pom.xml"):
        assert (JAVA_DIR / rel).is_file(), f"labs/images/java/{rel} is missing"


def test_same_base_image_as_term():
    base = _first_from(_dockerfile())
    assert base == _first_from(_read(TERM_DOCKERFILE)), (
        f"java image is FROM {base}, term is FROM {_first_from(_read(TERM_DOCKERFILE))}"
    )


def test_student_user_has_uid_1001_and_home_like_term():
    flat = _logical(_dockerfile())
    assert re.search(r"useradd\b[^&;|]*--uid[ =]1001\b[^&;|]*\bstudent\b", flat) or re.search(
        r"useradd\b[^&;|]*-u[ =]1001\b[^&;|]*\bstudent\b", flat
    ), "no `useradd --uid 1001 ... student`"
    assert "/home/student" in flat, "student home is not /home/student"


def test_dockerfile_installs_a_headless_jdk_21_and_maven():
    flat = _logical(_dockerfile())
    assert re.search(r"openjdk-21-jdk-headless|temurin-21|jdk-21|java-21", flat, re.I), (
        "no JDK 21 (headless) install"
    )
    assert not re.search(r"openjdk-(?:17|11|8|2[2-9])-", flat), "a JDK other than 21 is installed"
    assert re.search(r"\bmaven\b|apache-maven|mvn", flat, re.I), "Maven is not installed"


def test_settings_xml_makes_maven_offline_with_the_read_only_repository():
    text = _read(JAVA_DIR / "settings.xml")
    assert re.search(r"<offline>\s*true\s*</offline>", text), "settings.xml is not offline"
    assert re.search(r"<localRepository>\s*/opt/m2\s*</localRepository>", text), (
        "settings.xml does not point the local repository at /opt/m2"
    )


def test_dockerfile_installs_the_settings_for_every_user():
    flat = _logical(_dockerfile())
    assert re.search(r"COPY\s+(?:--\S+\s+)*settings\.xml\s+\S+", flat), "settings.xml is not copied"


def test_dockerfile_makes_m2_read_only_after_filling_it():
    flat = _logical(_dockerfile())
    assert "/opt/m2" in flat
    assert re.search(r"chmod\b[^&;|]*-R[^&;|]*\b(?:a|go|og)-w\b", flat) or (
        re.search(r"chown\b[^&;|]*root[^&;|]*/opt/m2", flat)
    ), "/opt/m2 is never made read-only (chmod a-w, or owned by root and not group-writable)"


def test_m2_seed_pom_pins_junit5_h2_hibernate6_and_a_logger():
    pom = _read(JAVA_DIR / "m2-seed" / "pom.xml")
    for needle in ("junit", "h2", "hibernate-core"):
        assert needle in pom, f"seed pom has no {needle}"
    assert re.search(r"slf4j|logback|log4j|tinylog", pom), "seed pom has no simple logger"
    versions = re.findall(r"<version>\s*([^<\s]+)\s*</version>", pom)
    assert versions, "no versions in the seed pom"
    assert not [v for v in versions if re.search(r"LATEST|RELEASE|SNAPSHOT|[\[(]", v)], (
        f"seed versions must be pinned, got {versions}"
    )
    assert re.search(r"<version>\s*6\.\d+[^<]*</version>", pom), "no Hibernate 6.x version"
    assert re.search(r"<version>\s*5\.\d+[^<]*</version>", pom), "no JUnit 5.x version"


def _tool_options() -> str:
    flat = _logical(_dockerfile())
    m = re.search(r"\bENV\b[^\n]*?JAVA_TOOL_OPTIONS\s*=?\s*(\"[^\"]*\"|'[^']*'|\S+)", flat)
    assert m, "the Dockerfile sets no ENV JAVA_TOOL_OPTIONS"
    return m.group(1).strip("\"'")


def test_jvm_options_are_serial_gc_with_a_heap_cap_that_fits_384mb():
    opts = _tool_options()
    assert "-XX:+UseSerialGC" in opts, opts
    xmx = re.search(r"-Xmx(\d+)([mMgG])", opts)
    pct = re.search(r"-XX:MaxRAMPercentage=(\d+(?:\.\d+)?)", opts)
    assert xmx or pct, f"no heap cap (-Xmx or -XX:MaxRAMPercentage) in {opts}"
    if xmx:
        mb = int(xmx.group(1)) * (1024 if xmx.group(2) in "gG" else 1)
        assert 64 <= mb <= 320, f"-Xmx{mb}m leaves no room for the JVM's other memory in 384 MB"
    else:
        assert float(pct.group(1)) <= 75, opts


def test_jvm_options_enable_class_data_sharing_and_fast_start_jit():
    opts = _tool_options()
    cds = r"-Xshare:(auto|on)|-XX:SharedArchiveFile=|-XX:\+AutoCreateSharedArchive"
    assert re.search(cds, opts), (
        f"class-data sharing is not enabled in {opts}"
    )
    assert re.search(r"-XX:TieredStopAtLevel=1|-XX:\+TieredCompilation", opts), (
        f"no fast-start JIT setting in {opts}"
    )


# ------------------------------------------------------------------ static: ci.yml image-java


def test_ci_has_the_image_java_job_that_follows_docker_like_image_term():
    jobs = _jobs()
    assert JOB in jobs, f"ci.yml has no job {JOB}"
    job = jobs[JOB]
    assert "docker" in _needs(job), f"{JOB} must need docker (pushes only a tested image)"
    assert set(_needs(job)) <= {"changes", "docker"}, f"{JOB} may need only changes/docker"
    assert "if" not in job, f"{JOB} must have no job-level condition, it follows docker"
    term = jobs["image-term"]
    assert _needs(job) == _needs(term) or set(_needs(job)) == set(_needs(term)), (
        f"{JOB} needs {_needs(job)} but image-term needs {_needs(term)}"
    )


def test_ci_image_java_has_a_per_ref_group_that_never_cancels():
    conc = _job().get("concurrency")
    assert isinstance(conc, dict), "image-java needs a job-level concurrency mapping"
    assert conc.get("cancel-in-progress") is False, conc
    assert "github.ref" in str(conc.get("group")), conc
    for other in ("image-term", "image-manager"):
        oc = _jobs()[other].get("concurrency")
        assert str(oc.get("group")) != str(conc.get("group")), f"same group as {other}"


def test_ci_image_java_may_write_packages_and_nothing_else():
    perms = _job().get("permissions") or {}
    assert perms.get("packages") == "write", perms
    assert perms.get("contents") == "read", perms
    assert set(perms) <= {"contents", "packages"}, perms


def _build_steps() -> list[dict]:
    return [s for s in _steps() if re.search(r"\bdocker\s+build\b", _run(s))]


def test_ci_image_java_builds_labs_images_java_with_sha_and_latest_tags():
    builds = _build_steps()
    assert builds, "no docker build step"
    run = _logical(_run(builds[0]))
    assert re.search(r"\blabs/images/java\b", run), run
    assert re.search(rf"-t\s+{re.escape(IMAGE_REPO)}:\$\{{\{{\s*github\.sha\s*\}}\}}", run), run
    assert re.search(rf"-t\s+{re.escape(IMAGE_REPO)}:latest\b", run), run


def test_ci_image_java_passes_the_apt_mirrors_when_the_dockerfile_takes_them():
    if not re.search(r"^\s*ARG\s+APT_MIRRORS\b", _dockerfile(), re.M):
        pytest.skip("the Dockerfile has no APT_MIRRORS argument")
    run = _logical(_run(_build_steps()[0]))
    assert "--build-arg APT_MIRRORS=" in run, "the build does not pass APT_MIRRORS (#545)"


def _checks() -> str:
    """All run text of the steps between the build and the first push."""
    steps = _steps()
    first_build = next(i for i, s in enumerate(steps) if re.search(r"docker\s+build", _run(s)))
    pushes = [i for i, s in enumerate(steps) if "docker push" in _run(s)]
    assert pushes, "no docker push step"
    assert first_build < pushes[0], "the push comes before the build"
    return "\n".join(_logical(_run(s)) for s in steps[first_build + 1 : pushes[0]])


def test_ci_image_java_checks_the_built_image_not_a_pulled_one_before_pushing():
    checks = _checks()
    assert re.search(rf"{re.escape(IMAGE_REPO)}:\$\{{\{{\s*github\.sha\s*\}}\}}", checks), (
        "the checks do not run the image built for this commit"
    )
    assert "docker pull" not in checks


def test_ci_image_java_checks_java_21_javac_and_jshell_as_student():
    checks = _checks()
    assert re.search(r"java\s+-version", checks), "no `java -version` check"
    assert re.search(r"\b21\b", checks), "the 21 of `java -version` is never checked"
    assert "javac" in checks, "no javac check"
    assert "jshell" in checks, "no jshell check"
    assert re.search(r"-u\s+student|--user[ =]student|su\s+(-\s+)?student|-u\s+1001", checks), (
        "the tools are not run as student"
    )


def test_ci_image_java_runs_the_maven_sample_offline_under_production_like_limits():
    checks = _checks()
    runs = [ln for ln in re.split(r"(?=\bdocker\s+run\b)", checks) if "mvn" in ln]
    assert runs, "no docker run of mvn"
    mvn = runs[0]
    assert re.search(r"mvn\s+(-\S+\s+)*-o\b|mvn\s+(-\S+\s+)*--offline\b", mvn), mvn
    assert re.search(r"--network[ =]none", mvn), "mvn is not run with --network none"
    assert re.search(r"--memory[ =]512m|-m\s+512m", mvn), "mvn is not run with --memory 512m"
    assert re.search(r"--cpus[ =]1\b", mvn), "mvn is not run with --cpus 1"
    assert re.search(r"\btest\b", mvn), "mvn does not run the test phase"


def test_ci_image_java_sample_has_a_junit5_test_and_an_h2_hibernate_entity():
    # The job's sample is the one the exam uses, or one of its own under labs/images/java/.
    # Either way the checked project must exist in the repository and not be empty.
    checks = _checks()
    sample_dirs = [REPO_ROOT / "labs" / "images" / "java", SAMPLE]
    text = " ".join(
        p.read_text(encoding="utf-8", errors="replace")
        for d in sample_dirs
        for p in d.rglob("*.java")
    )
    assert "org.junit.jupiter" in text and "@Test" in text, "no JUnit 5 test in the sample"
    assert "jakarta.persistence" in text and "@Entity" in text, "no JPA entity in the sample"
    assert re.search(r"sample|labs/images/java|tests/acceptance", checks), (
        "the job's mvn check does not name its sample project"
    )


def test_ci_image_java_checks_hello_world_at_384m_under_two_seconds():
    checks = _checks()
    assert re.search(r"--memory[ =]384m|-m\s+384m", checks), "no run with --memory 384m"
    assert re.search(r"\bjava\b[^\n]*\bHello|\bHello\b", checks) or "hello" in checks.lower(), (
        "no hello-world run"
    )
    limit = r"\b2000\b|\b2\s*s\b|\b2\.0\b|-lt\s+2\b|timeout\s+2\b|\b2000000000\b"
    assert re.search(limit, checks), (
        "the 2 s limit is not stated in the check"
    )


def test_ci_image_java_prints_the_image_size_in_the_job_summary():
    summary = [s for s in _steps() if "GITHUB_STEP_SUMMARY" in _run(s)]
    assert summary, "no step writes to $GITHUB_STEP_SUMMARY"
    text = "\n".join(_run(s) for s in summary)
    assert re.search(r"docker\s+(image\s+inspect|images|image\s+ls)", text), (
        "the summary step does not read the image size from docker"
    )
    assert re.search(r"size", text, re.I), "the summary text does not say size"


def test_ci_image_java_login_reads_the_token_from_env_and_runs_only_on_main_push():
    logins = [s for s in _steps() if "docker login" in _run(s) and "ghcr.io" in _run(s)]
    assert logins, "no GHCR login step"
    for s in logins:
        env = s.get("env") or {}
        assert str(env.get("GHCR_TOKEN", "")).replace(" ", "") == "${{secrets.GITHUB_TOKEN}}", env
        assert "${{ secrets" not in _run(s) and "GHCR_TOKEN" in _run(s)
        cond = str(s.get("if", ""))
        assert "github.event_name == 'push'" in cond and "refs/heads/main" in cond, cond


def test_ci_image_java_pushes_only_on_a_push_to_main():
    pushes = _push_steps()
    assert pushes, "no docker push step"
    for s, _lines in pushes:
        cond = str(s.get("if", ""))
        assert "github.event_name == 'push'" in cond and "refs/heads/main" in cond, (
            f"push step {s.get('name')!r} is not limited to a push to main: {cond!r}"
        )


def test_ci_image_java_pushes_the_sha_tag_and_latest_only_behind_the_ci_paths_guard():
    pushes = _push_steps()
    all_lines = [ln for _s, lines in pushes for ln in lines]
    assert any(IMAGE_REPO in ln for ln in all_lines), "no push of the java image"
    assert all(IMAGE_REPO in ln for ln in all_lines), f"a push of another image: {all_lines}"
    assert any(":latest" in ln for ln in all_lines), "never pushes :latest"
    assert any("SHA" in ln or "github.sha" in ln for ln in all_lines), "never pushes the sha tag"
    for s, lines in pushes:
        run = _run(s)
        for ln in lines:
            if re.search(r"(^|\s)(-a|--all-tags)(\s|$)", ln):
                pytest.fail(f"`docker push --all-tags` fans out to :latest: {ln.strip()!r}")
            if ":latest" in ln:
                before = run[: run.index(ln)]
                assert re.search(r"ci_paths\.py.*deploys", before, re.S), (
                    f"{ln.strip()!r} pushes :latest without the ci_paths deploys guard (D154)"
                )
                assert ln != ln.lstrip(), "the :latest push must sit inside the conditional"


def test_ci_image_java_latest_guard_has_the_history_it_needs():
    # L17/D154: the guard reads the history between the two commits, so a shallow checkout
    # must be deepened before ci_paths runs.
    for s, _lines in _push_steps():
        run = _run(s)
        if "ci_paths" in run:
            assert re.search(r"fetch\b[^\n]*(--unshallow|--depth|origin\s+main)", run), (
                "the guard runs without fetching origin/main"
            )


def test_ci_image_java_exists_as_the_third_image_job_without_touching_the_others():
    jobs = _jobs()
    for name in ("image-term", "image-manager"):
        assert name in jobs, f"{name} was removed"
    steps = jobs["image-term"].get("steps") or []
    assert not any("lf-lab-java" in str(s) for s in steps), "image-term must not build java"


# ------------------------------------------------------------------ static: deploy.sh


def test_deploy_pulls_lf_lab_java_latest_next_to_lf_lab_term():
    text = _read(DEPLOY)
    lines = text.splitlines()

    def idx(pred) -> int:
        hits = [i for i, ln in enumerate(lines) if pred(ln)]
        assert hits, "line not found"
        return hits[0]

    term = idx(lambda ln: "lf-lab-term:latest" in ln and "pull" in ln)
    java = idx(lambda ln: "lf-lab-java:latest" in ln and "pull" in ln)
    login = idx(lambda ln: '"$docker" login' in ln)
    logout = idx(lambda ln: '"$docker" logout' in ln)
    assert login < java < logout, "the java pull is outside the throw-away GHCR login"
    assert abs(java - term) <= 2, "the java pull is not next to the term pull"
    assert "image_prefix" in lines[java], "the java image must come from $image_prefix like term"
    assert "pull_ok=0" in lines[java] or "die" in lines[java], (
        "a failed java pull must fail the deploy like the term pull"
    )


# ------------------------------------------------------------------ docker helpers


def _docker(*args: str, timeout: int = 600, stdin: bytes | None = None):
    return subprocess.run(
        ["docker", *args], capture_output=True, timeout=timeout, input=stdin
    )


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


def _flags(memory: str | None = None, cpus: str | None = None, network: str | None = None):
    flags = [
        "--rm", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--entrypoint", "sh", "-u", "student", "-w", "/home/student",
    ]
    if memory:
        flags += ["--memory", memory, "--memory-swap", memory]
    if cpus:
        flags += ["--cpus", cpus]
    if network:
        flags += ["--network", network]
    return flags


def _sh(image: str, script: str, *, stdin: bytes | None = None, timeout: int = 600, **kw):
    extra = ["-i"] if stdin is not None else []
    return _docker(
        "run", *extra, *_flags(**kw), image, "-c", script, timeout=timeout, stdin=stdin
    )


def _ok(res, what: str) -> str:
    out = _text(res.stdout)
    err = _text(res.stderr)
    assert res.returncode == 0, f"{what} failed (exit {res.returncode}):\n{out}\n{err}"
    return out


# ------------------------------------------------------------------ docker cases


@pytest.mark.docker
def test_docker_image_builds(java_image):
    assert java_image


@pytest.mark.docker
def test_docker_student_is_uid_1001_with_home_like_term(java_image):
    out = _ok(_sh(java_image, "id -u; id -un; echo $HOME"), "id").split()
    assert out[:3] == ["1001", "student", "/home/student"], out


@pytest.mark.docker
def test_docker_same_os_as_term(java_image):
    out = _ok(_sh(java_image, ". /etc/os-release; echo $ID $VERSION_ID"), "os-release")
    assert out.split() == ["ubuntu", "24.04"], out


@pytest.mark.docker
def test_docker_java_version_says_21(java_image):
    res = _sh(java_image, "java -version 2>&1")
    out = _ok(res, "java -version")
    assert re.search(r'(openjdk|java) version "21[.\d]*"', out), out


@pytest.mark.docker
def test_docker_javac_runs_as_student_and_compiles_a_class(java_image):
    script = (
        "mkdir -p w && cd w && "
        "printf 'public class A { public static void main(String[] a) "
        "{ System.out.println(6 * 7); } }' > A.java && "
        "javac A.java 2>/dev/null && java A 2>/dev/null"
    )
    assert _ok(_sh(java_image, script), "javac + java").strip() == "42"


@pytest.mark.docker
def test_docker_javac_reports_a_plain_compile_error_and_fails(java_image):
    script = (
        "mkdir -p w && cd w && printf 'class B { int x = ; }' > B.java && javac B.java 2>&1"
    )
    res = _sh(java_image, script)
    assert res.returncode != 0
    assert "B.java:1" in _text(res.stdout), _text(res.stdout)


@pytest.mark.docker
def test_docker_jshell_runs_as_student_and_evaluates(java_image):
    res = _sh(java_image, "jshell -s 2>/dev/null", stdin=b"System.out.println(40 + 2)\n/exit\n")
    assert "42" in _ok(res, "jshell"), _text(res.stdout)


@pytest.mark.docker
def test_docker_jshell_works_in_the_384m_lab_limits(java_image):
    res = _sh(
        java_image, "jshell -s 2>/dev/null", stdin=b"int x = 6 * 7\nSystem.out.println(x)\n/exit\n",
        memory="384m", cpus="1", network="none",
    )
    assert "42" in _ok(res, "jshell at 384m"), _text(res.stdout)


@pytest.mark.docker
def test_docker_the_m2_repository_is_not_writable_by_student(java_image):
    res = _sh(java_image, "touch /opt/m2/x 2>/dev/null && echo WROTE; mkdir /opt/m2/d 2>/dev/null "
                          "&& echo WROTE; test -d /opt/m2 && echo THERE")
    out = _ok(res, "m2 write probe")
    assert "THERE" in out and "WROTE" not in out, out


def _m2_jars(image: str) -> list[str]:
    out = _ok(_sh(image, "find /opt/m2 -name '*.jar' -type f"), "find /opt/m2")
    return [ln.strip() for ln in out.splitlines() if ln.strip()]


def _coordinates(jars: list[str], artifact: str, versions: str) -> tuple[str, str, str]:
    art = re.escape(artifact)
    pat = re.compile(rf"^/opt/m2/(.+)/{art}/({versions})/{art}-\2\.jar$")
    found = []
    for j in jars:
        m = pat.match(j)
        if m:
            found.append((m.group(1).replace("/", "."), artifact, m.group(2)))
    assert found, f"no {artifact} {versions} jar under /opt/m2 (found {len(jars)} jars)"
    return max(found, key=lambda c: [int(x) for x in re.findall(r"\d+", c[2])])


@pytest.mark.docker
def test_docker_m2_holds_junit5_h2_hibernate6_and_a_logger(java_image):
    jars = _m2_jars(java_image)
    _coordinates(jars, "junit-jupiter-api", r"5\.[^/]+")
    _coordinates(jars, "junit-jupiter-engine", r"5\.[^/]+")
    _coordinates(jars, "h2", r"[^/]+")
    _coordinates(jars, "hibernate-core", r"6\.[^/]+")
    assert any(re.search(r"slf4j|logback|log4j|tinylog", j) for j in jars), "no simple logger jar"
    assert any("jakarta.persistence-api" in j for j in jars), "no Jakarta Persistence API jar"


def _sample_tar(jars: list[str]) -> bytes:
    deps = []
    for art, versions, scope in (
        ("junit-jupiter-api", r"5\.[^/]+", "test"),
        ("junit-jupiter-engine", r"5\.[^/]+", "test"),
        ("h2", r"[^/]+", None),
        ("hibernate-core", r"6\.[^/]+", None),
    ):
        g, a, v = _coordinates(jars, art, versions)
        s = f"<scope>{scope}</scope>" if scope else ""
        deps.append(
            f"    <dependency><groupId>{g}</groupId><artifactId>{a}</artifactId>"
            f"<version>{v}</version>{s}</dependency>"
        )
    plugins = []
    for art in ("maven-compiler-plugin", "maven-surefire-plugin"):
        g, a, v = _coordinates(jars, art, r"[^/]+")
        plugins.append(
            f"      <plugin><groupId>{g}</groupId><artifactId>{a}</artifactId>"
            f"<version>{v}</version></plugin>"
        )
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for p in sorted(SAMPLE.rglob("*")):
            if not p.is_file():
                continue
            data = p.read_bytes()
            if p.name == "pom.xml":
                text = data.decode("utf-8").replace("@DEPENDENCIES@", "\n".join(deps))
                data = text.replace("@PLUGINS@", "\n".join(plugins)).encode()
            info = tarfile.TarInfo(str(p.relative_to(SAMPLE)).replace(os.sep, "/"))
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _mvn_sample(image: str, mvn: str):
    jars = _m2_jars(image)
    script = f"mkdir -p sample && tar -xf - -C sample && cd sample && {mvn} 2>&1"
    return _sh(
        image, script, stdin=_sample_tar(jars), memory="512m", cpus="1", network="none",
        timeout=900,
    )


def _assert_sample_passed(res, what: str) -> None:
    out = _text(res.stdout)
    assert res.returncode == 0, f"{what} failed (exit {res.returncode}):\n{out[-3000:]}"
    assert "ERROR" not in out and "BUILD FAILURE" not in out, out[-3000:]


@pytest.mark.docker
def test_docker_mvn_offline_test_passes_on_the_sample_without_network_in_512m(java_image):
    _assert_sample_passed(_mvn_sample(java_image, "mvn -o -q test"), "mvn -o -q test")


@pytest.mark.docker
def test_docker_the_sample_test_really_ran_the_junit5_and_hibernate_code(java_image):
    res = _mvn_sample(java_image, "mvn -o test && cat target/surefire-reports/*.txt")
    out = _text(res.stdout)
    assert res.returncode == 0, out[-3000:]
    assert re.search(r"Tests run: 1, Failures: 0, Errors: 0", out), out[-3000:]
    assert "PersonTest" in out, out[-3000:]


@pytest.mark.docker
def test_docker_maven_is_offline_by_settings_even_without_the_o_flag(java_image):
    _assert_sample_passed(_mvn_sample(java_image, "mvn -q test"), "mvn -q test")


@pytest.mark.docker
def test_docker_the_jvm_defaults_are_serial_gc_with_a_heap_that_fits_384mb(java_image):
    res = _sh(
        java_image, "java -XX:+PrintFlagsFinal -version 2>/dev/null",
        memory="384m", cpus="1", network="none",
    )
    out = _ok(res, "PrintFlagsFinal")
    assert re.search(r"bool\s+UseSerialGC\s*=\s*true", out), "serial GC is not on"
    heap = int(re.search(r"size_t\s+MaxHeapSize\s*=\s*(\d+)", out).group(1))
    mb = heap / (1024 * 1024)
    assert 64 <= mb <= 320, f"max heap is {mb:.0f} MB, it must leave room for the JVM in 384 MB"
    assert re.search(r"intx\s+TieredStopAtLevel\s*=\s*1\b|bool\s+TieredCompilation\s*=\s*true", out)


@pytest.mark.docker
def test_docker_class_data_sharing_is_active(java_image):
    res = _sh(java_image, "java -Xshare:auto -version 2>&1", memory="384m")
    out = _ok(res, "java -version")
    assert "sharing" in out, f"the JVM does not report class-data sharing:\n{out}"


HELLO = (
    "mkdir -p h && cd h && "
    "printf 'public class Hello { public static void main(String[] a) "
    "{ System.out.println(\"hello\"); } }' > Hello.java && javac Hello.java 2>/dev/null && "
    "s=$(date +%s%N) && java Hello 2>/dev/null > out.txt; rc=$?; e=$(date +%s%N); "
    "cat out.txt; echo MS=$(( (e - s) / 1000000 )); exit $rc"
)


@pytest.mark.docker
def test_docker_hello_world_runs_in_under_two_seconds_at_384m(java_image):
    # Warm-up run first: the first start of a fresh container reads the JDK from disk, and the
    # lab flow (student compiles, then runs) always has javac before java. Best of three.
    times = []
    for _ in range(3):
        res = _sh(java_image, HELLO, memory="384m", cpus="1", network="none")
        out = _ok(res, "hello world")
        assert "hello" in out.splitlines()[0], out
        times.append(int(re.search(r"MS=(\d+)", out).group(1)))
    assert min(times) < 2000, f"java Hello took {times} ms inside the container (limit 2000)"
    assert times[0] < 4000, f"even the cold first run took {times[0]} ms"


@pytest.mark.docker
def test_docker_a_program_over_the_heap_cap_dies_with_out_of_memory_not_the_container(java_image):
    script = (
        "mkdir -p o && cd o && printf 'public class Fill { public static void main(String[] a) "
        "{ java.util.List<byte[]> l = new java.util.ArrayList<>(); "
        "while (true) l.add(new byte[1<<20]); } }' > Fill.java && javac Fill.java 2>/dev/null && "
        "java Fill 2>&1; echo RC=$?"
    )
    res = _sh(java_image, script, memory="384m", cpus="1", network="none")
    out = _ok(res, "fill the heap")
    assert "OutOfMemoryError" in out, f"the JVM was killed instead of reporting OOM:\n{out[-800:]}"
