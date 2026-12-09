"""Acceptance tests for issue #880: CI installs runsc from the release pinned in bootstrap.sh.

On 2026-12-09 the docker shards failed at `apt-get update` because the gVisor apt repository had a
short-lived hash mismatch. CI must not depend on that repository: the `docker` job downloads the
`runsc` binary of the release pinned in `labs/deploy/bootstrap/bootstrap.sh` (`RUNSC_RELEASE`),
verifies it with `sha512sum -c` against `RUNSC_SHA512` of the same file before installing anything,
and registers it as the Docker `runsc` runtime. D245 amendment 1: the `image-java` job may do the
same (#875); it passes when it installs no runsc at all or installs the pinned one.

Static exam: it reads `.github/workflows/ci.yml` and `bootstrap.sh`; no Docker is needed. Comment
lines of the run scripts are ignored, so a comment cannot satisfy or break a rule.

Kept from older exams: the `docker` job step named "... register it with Docker" (#651), the
`runsc-suid` runtime with `--allow-suid` (D179, D181), `systemctl reload docker` (#651, #727), the
`.runsc.path` check through `docker info`, and the #50 rule that no `runsc*` file other than
`runsc` is placed next to the installed `runsc`.
"""

import re
from pathlib import Path

import pytest
import yaml

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
CI_YML = REPO_ROOT / ".github" / "workflows" / "ci.yml"
BOOTSTRAP = REPO_ROOT / "labs" / "deploy" / "bootstrap" / "bootstrap.sh"

WF = yaml.safe_load(CI_YML.read_text(encoding="utf-8"))
JOBS = WF["jobs"]

APT_ROUTE = [
    (r"gvisor/releases\s+release\s+main", "the gVisor apt source line"),
    (r"gvisor\.list", "the gvisor.list apt source file"),
    (r"gvisor-archive-keyring", "the gvisor apt keyring"),
    (r"gvisor\.dev/archive\.key", "the gvisor apt signing key download"),
    (r"\bapt(-get)?\b[^\n]*\binstall\b[^\n]*\brunsc\b", "apt installing runsc"),
]
INSTALLS_RUNSC = re.compile(
    r"gvisor/releases|gvisor\.dev|\brunsc\s+install\b|\binstall\b[^\n]*\brunsc\b"
)


def _lines(job: str) -> list[str]:
    """Logical script lines of every step of a job: continuations joined, comments dropped."""
    out: list[str] = []
    for step in JOBS[job].get("steps", []):
        text = step.get("run", "") or ""
        text = re.sub(r"\\\n\s*", " ", text)
        for raw in text.splitlines():
            ln = raw.strip()
            if ln and not ln.startswith("#"):
                out.append(ln)
    return out


def _all_text(job: str) -> str:
    parts = [ln for ln in _lines(job)]
    for step in JOBS[job].get("steps", []):
        parts.append(str(step.get("uses", "")))
        parts.append(str(step.get("with", "")))
    return "\n".join(parts)


def _pinned() -> tuple[str, str]:
    src = BOOTSTRAP.read_text(encoding="utf-8")
    rel = re.search(r"^RUNSC_RELEASE=(\S+)", src, re.M)
    sha = re.search(r"^RUNSC_SHA512=([0-9a-f]{128})\s*$", src, re.M)
    assert rel and sha, "bootstrap.sh no longer pins RUNSC_RELEASE and RUNSC_SHA512"
    return rel.group(1), sha.group(1)


def _first(lines: list[str], pattern: str, start: int = 0) -> int | None:
    for i in range(start, len(lines)):
        if re.search(pattern, lines[i]):
            return i
    return None


def _assigned_from_bootstrap(lines: list[str], key: str) -> str:
    """Name of the shell variable that is set from `KEY=` of bootstrap.sh."""
    for ln in lines:
        m = re.match(rf"^(\w+)=\$\(.*\b{key}=.*bootstrap\.sh", ln)
        if m:
            return m.group(1)
    raise AssertionError(f"no variable is read from {key} of labs/deploy/bootstrap/bootstrap.sh")


def _install_destinations(lines: list[str]) -> list[str]:
    dests = []
    for ln in lines:
        m = re.match(r"^(?:sudo\s+)?(?:install|cp|mv|ln)\s+(.*)$", ln)
        if m:
            toks = [t.strip("\"'") for t in m.group(1).split() if not t.startswith("-")]
            if len(toks) >= 2:
                dests.append(toks[-1])
    return dests


def _check_pinned_install(job: str) -> None:
    """The job downloads the pinned runsc, checks its sha512, then installs and registers it."""
    lines = _lines(job)
    rel, sha = _pinned()
    text = "\n".join(lines)
    assert rel not in text and sha not in text, \
        f"{job}: the release or the hash is typed into ci.yml; read them from bootstrap.sh"
    rel_var = _assigned_from_bootstrap(lines, "RUNSC_RELEASE")
    sum_var = _assigned_from_bootstrap(lines, "RUNSC_SHA512")

    dl = _first(lines, r"\b(curl|wget)\b[^\n]*gvisor/releases/")
    assert dl is not None, f"{job}: runsc is not downloaded from the gVisor release bucket"
    url = re.search(r"gvisor/releases/release/\$\{?(\w+)\}?/x86_64/runsc\b", lines[dl])
    assert url, f"{job}: download is not .../release/<release>/x86_64/runsc: {lines[dl]}"
    assert url.group(1) == rel_var, f"{job}: URL release is not the pinned one: {lines[dl]}"
    out = re.search(r"(?:-o|-O)\s+\"?([^\"\s]+)\"?", lines[dl])
    assert out, f"{job}: the download is not written to a named file: {lines[dl]}"
    downloaded = out.group(1)
    assert "||" not in lines[dl] or "exit" in lines[dl], f"{job}: download failure is swallowed"

    chk = _first(lines, r"\bsha512sum\b[^\n]*(\s-c\b|--check)")
    assert chk is not None, f"{job}: the download is not verified with sha512sum -c"
    assert re.search(rf"\${{?{sum_var}\b", lines[chk]), \
        f"{job}: the check does not use the hash read from RUNSC_SHA512: {lines[chk]}"
    assert downloaded in lines[chk], f"{job}: the check is not on the downloaded file: {lines[chk]}"
    assert not re.search(r"\|\|\s*(true|:)", lines[chk]), f"{job}: a failed check is ignored"
    assert dl < chk, f"{job}: the check comes before the download"

    install_pat = r"^(?:sudo\s+)?(?:install|cp|mv|chmod)\b|\binstall\b\s*$|\brunsc\"?\s+install\b"
    early = next(
        (i for i, ln in enumerate(lines)
         if re.search(r"runsc|daemon\.json", ln) and re.search(install_pat, ln)),
        None,
    )
    assert early is not None and chk < early, \
        f"{job}: runsc is installed or registered before the sha512 check: {lines[early]!r}"

    dests = _install_destinations(lines)
    runsc_dests = [d for d in dests if d.rsplit("/", 1)[-1].startswith("runsc")]
    assert runsc_dests, f"{job}: the verified runsc is never installed"
    for d in runsc_dests:
        assert d.rsplit("/", 1)[-1] == "runsc", \
            f"{job}: #50 rule, only `runsc` may be placed, got {d}"
    assert len(set(runsc_dests)) == len(runsc_dests), f"{job}: runsc is placed twice"
    kept = [d for d in runsc_dests if "RUNNER_TEMP" not in d]
    assert kept, f"{job}: runsc is only kept in a temp dir: {runsc_dests}"

    reg_install = None
    for i, ln in enumerate(lines):
        m = re.match(r"^(?:sudo\s+)?\"?(\S*runsc)\"?\s+install\b", ln)
        if m and (m.group(1) != "runsc" or "/usr/local/bin/runsc" in kept):
            reg_install = i
    reg_json = _first(lines, r"\.runtimes(\[\"runsc\"\]|\.runsc)\s*=")
    reg = [i for i in (reg_install, reg_json) if i is not None]
    assert reg, f"{job}: the pinned runsc is not registered as the Docker runsc runtime"
    assert min(reg) > chk, f"{job}: registered before the sha512 check"


# ------------------------------------------------------------------ no apt route


@pytest.mark.parametrize("job", sorted(JOBS))
def test_no_job_uses_the_gvisor_apt_repository_or_apt_installs_runsc(job):
    text = _all_text(job)
    for pattern, what in APT_ROUTE:
        assert not re.search(pattern, text), f"job {job} still has {what}"


def test_ci_has_no_gvisor_apt_route_anywhere_in_the_file():
    code = "\n".join(
        ln for ln in CI_YML.read_text(encoding="utf-8").splitlines()
        if not ln.strip().startswith("#")
    )
    for pattern, what in APT_ROUTE:
        assert not re.search(pattern, code), f"ci.yml still has {what}"


# ------------------------------------------------------------------ docker job


def test_docker_job_has_the_runsc_step_named_as_older_exams_expect():
    names = [s.get("name", "") for s in JOBS["docker"]["steps"]]
    assert any("register it with Docker" in n for n in names), names


def test_docker_job_downloads_the_pinned_release_checks_sha512_first_and_registers_runsc():
    _check_pinned_install("docker")


def test_docker_job_reads_pinned_release_and_hash_from_bootstrap_not_from_ci_yml():
    lines = _lines("docker")
    _assigned_from_bootstrap(lines, "RUNSC_RELEASE")
    _assigned_from_bootstrap(lines, "RUNSC_SHA512")
    rel, sha = _pinned()
    text = "\n".join(lines)
    assert rel not in text and sha not in text
    assert "/latest/" not in text and "release/latest" not in text


def test_docker_job_still_checks_runsc_path_through_docker_info():
    lines = _lines("docker")
    chk = [ln for ln in lines if "docker info" in ln and ".runsc.path" in ln]
    assert chk, "no `docker info ... .runsc.path` check"
    assert "jq -e" in chk[0], chk[0]


def test_docker_job_registration_comes_before_the_docker_info_check_and_a_reload():
    lines = _lines("docker")
    reload_i = _first(lines, r"systemctl reload docker")
    info_i = _first(lines, r"docker info[^\n]*\.runsc\.path")
    assert reload_i is not None, "no `systemctl reload docker`"
    assert info_i is not None and reload_i < info_i, "the runtime is checked before docker reloads"


def test_docker_job_still_registers_runsc_suid_with_allow_suid_from_the_pinned_binary():
    lines = _lines("docker")
    suid = [ln for ln in lines if "runsc-suid" in ln and "--allow-suid" in ln and "jq" in ln]
    assert suid, "runsc-suid is no longer registered with --allow-suid (D179, D181)"
    path = re.search(r'"path":\s*"([^"]+)"', suid[0])
    assert path, suid[0]
    dests = _install_destinations(lines)
    assert path.group(1) in dests, f"runsc-suid path {path.group(1)} is not the pinned runsc"
    assert not path.group(1).startswith("/usr/local/bin/"), \
        "#50: runsc-suid must live outside /usr/local/bin"
    assert any("runsc-suid" in ln and "docker info" in ln for ln in lines), \
        "no docker info check that runsc-suid is loaded"


def test_docker_job_places_no_runsc_file_but_runsc_and_not_in_usr_local_bin_beside_it():
    lines = _lines("docker")
    for d in _install_destinations(lines):
        base = d.rsplit("/", 1)[-1]
        if base.startswith("runsc"):
            assert base == "runsc", f"#50 rule: stray runsc* file {d}"
    for ln in lines:
        assert not re.search(r"/usr/local/bin/runsc\w*[-.]", ln), ln


def test_bootstrap_still_pins_release_and_hash_in_the_form_ci_reads():
    src = BOOTSTRAP.read_text(encoding="utf-8")
    assert re.search(r"^RUNSC_RELEASE=\S+$", src, re.M)
    assert re.search(r"^RUNSC_SHA512=[0-9a-f]{128}$", src, re.M)
    assert re.search(r'^RUNSC_OVERLAY="[^"]+"$', src, re.M)
    assert "gvisor/releases/release/$RUNSC_RELEASE/x86_64" in src


# ------------------------------------------------------------------ other jobs (#875, D245 am. 1)


@pytest.mark.parametrize("job", sorted(j for j in JOBS if j != "docker"))
def test_any_other_job_that_installs_runsc_uses_the_pinned_release_with_sha512(job):
    text = "\n".join(_lines(job))
    if not INSTALLS_RUNSC.search(text):
        return  # installs no runsc: nothing to pin
    _check_pinned_install(job)
