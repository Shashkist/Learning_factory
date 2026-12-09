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
import shlex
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
RUNSC_JSON = r"""\.runtimes(\[\s*["']runsc["']\s*\]|\.runsc)(?![\w-])|["']runsc["']\s*:\s*\{"""
# a job counts as installing runsc: download, `runsc install`, install/cp/mv of a runsc file, or
# registering the runtime through daemon.json (jq `.runtimes.runsc`, `.runtimes["runsc"]`, JSON)
INSTALLS_RUNSC = re.compile(
    r"gvisor/releases|gvisor\.dev|\brunsc\s+install\b|\b(install|cp|mv)\b[^\n]*\brunsc\b|"
    + RUNSC_JSON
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


def _norm(text: str) -> str:
    """`${NAME}` and `$NAME` are the same path."""
    return re.sub(r"\$\{(\w+)\}", r"$\1", text)


_SEPARATORS = re.compile(r"^[&|;()]+$")
_FLAGS_WITH_VALUE = {"-m", "-o", "-g", "-t", "-S", "--mode", "--owner", "--group", "--suffix"}


def _commands(line: str) -> list[tuple[list[str], list[str]]]:
    """Split one script line into simple commands: (argument words, redirect targets)."""
    lex = shlex.shlex(line, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        toks = list(lex)
    except ValueError:
        toks = line.split()
    cmds: list[tuple[list[str], list[str]]] = []
    args: list[str] = []
    redirects: list[str] = []
    i = 0
    while i < len(toks):
        t = _norm(toks[i])
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        if _SEPARATORS.match(t):
            cmds.append((args, redirects))
            args, redirects = [], []
        elif re.fullmatch(r"[<>]+&?", t):
            if t.startswith(">") and not t.endswith("&"):
                redirects.append(_norm(nxt))
            i += 1
        elif t.isdigit() and re.match(r"^[<>]", nxt):
            pass
        else:
            args.append(t)
        i += 1
    cmds.append((args, redirects))
    out = []
    for a, r in cmds:
        while a and a[0] == "sudo":
            a = a[1:]
            while a and a[0] in ("-E", "-n", "-H"):
                a = a[1:]
        while a and re.match(r"^\w+=", a[0]):
            a = a[1:]
        if a or r:
            out.append((a, r))
    return out


def _writes(line: str) -> list[tuple[str, str, list[str]]]:
    """Files a script line writes: (target, command name, source words)."""
    found: list[tuple[str, str, list[str]]] = []
    for args, redirects in _commands(line):
        found += [(r, "redirect", []) for r in redirects]
        if not args:
            continue
        name, rest = args[0], args[1:]
        if name in ("cp", "mv", "install", "ln"):
            nonflags: list[str] = []
            target_dir = None
            skip = False
            for idx, a in enumerate(rest):
                if skip:
                    skip = False
                    if rest[idx - 1] == "-t":
                        target_dir = a
                    continue
                if a in _FLAGS_WITH_VALUE:
                    skip = True
                elif a.startswith("--target-directory="):
                    target_dir = a.split("=", 1)[1]
                elif a.startswith("-"):
                    if a == "-d" and name == "install":
                        nonflags = []
                        break
                else:
                    nonflags.append(a)
            if target_dir is not None:
                found += [(f"{target_dir}/{s.rsplit('/', 1)[-1]}", name, [s]) for s in nonflags]
            elif len(nonflags) >= 2:
                found.append((nonflags[-1], name, nonflags[:-1]))
        elif name in ("curl", "wget"):
            for idx, a in enumerate(rest):
                combined = re.fullmatch(r"-[a-zA-Z]*[oO]", a) is not None  # e.g. -fsSLo FILE
                if (combined or a in ("--output", "--output-document")) and idx + 1 < len(rest):
                    found.append((rest[idx + 1], name, ["<url>"]))
                m = re.match(r"^(?:--output(?:-document)?=)(.+)$", a)
                if m:
                    found.append((m.group(1), name, ["<url>"]))
        elif name == "tee":
            found += [(a, "tee", []) for a in rest if not a.startswith("-")]
        elif name == "dd":
            found += [(a[3:], "dd", []) for a in rest if a.startswith("of=")]
        elif name == "sed" and any(re.match(r"^-\w*i|^--in-place", a) for a in rest):
            found.append((rest[-1], "sed", []))
    return found


def _install_destinations(lines: list[str]) -> list[str]:
    dests = []
    for ln in lines:
        for target, name, _src in _writes(ln):
            if name in ("cp", "mv", "install", "ln"):
                dests.append(target)
    return dests


def _step_of_lines(job: str) -> list[int]:
    out: list[int] = []
    for idx, step in enumerate(JOBS[job].get("steps", [])):
        text = re.sub(r"\\\n\s*", " ", step.get("run", "") or "")
        out += [idx for raw in text.splitlines() if raw.strip() and not raw.strip().startswith("#")]
    return out


def _assert_check_cannot_fail(job: str, line: str) -> None:
    m = re.search(r"\bsha512sum\b", line)
    assert m, line
    prefix, rest = line[: m.start()], re.sub(r"\d*>&\d*", "", line[m.end():])
    assert not re.match(r"^\s*!", prefix) and not re.search(r"\b(if|while|until|then)\b", prefix), \
        f"{job}: the check is negated or conditional: {line}"
    assert not re.search(r"&&|\|\||[;&]", prefix), f"{job}: the check can be skipped: {line}"
    rest = re.sub(r"\s*\|\|\s*(exit\s+[1-9]\d*|false)\s*$", "", rest)
    assert not re.search(r"\|\||[;&|]", rest), \
        f"{job}: a failed check is ignored (only `|| exit N` or `|| false` may follow): {line}"


def _assert_step_lets_a_failure_stop(job: str, step: dict) -> None:
    where = f"{job}: step {step.get('name', '?')!r}"
    assert "if" not in step, f"{where} has an `if:`, the check may be skipped"
    assert "continue-on-error" not in step, f"{where} has `continue-on-error`"
    assert "continue-on-error" not in JOBS[job], f"{job}: the job has `continue-on-error`"
    script = re.sub(r"\\\n\s*", " ", step.get("run", "") or "")
    code = "\n".join(ln for ln in script.splitlines() if not ln.strip().startswith("#"))
    assert not re.search(r"\bset\s+(\+[a-zA-Z]*e\b|\+o\s+errexit)", code), \
        f"{where} turns errexit off (set +e)"
    shell = step.get("shell") or (JOBS[job].get("defaults", {}).get("run", {}) or {}).get("shell") \
        or (WF.get("defaults", {}).get("run", {}) or {}).get("shell")
    # GitHub runs `shell: bash` as `bash --noprofile --norc -eo pipefail {0}` and `shell: sh` as
    # `sh -e {0}`: errexit is on. A custom shell string is run as written and needs -e itself.
    if shell and str(shell).strip() not in ("bash", "sh"):
        assert re.search(r"(^|\s)-[a-z]*e[a-z]*\b|errexit", str(shell)), \
            f"{where} uses shell {shell!r} without -e"


def _only_chmods_file(line: str, path: str) -> bool:
    """The line only makes the downloaded file executable (`chmod +x FILE`, `chmod 0755 FILE`)."""
    cmds = _commands(line)
    if not cmds:
        return False
    mode = r"[0-7]{3,4}|[ugoa]*[-+=][rwxXst]+(,[ugoa]*[-+=][rwxXst]+)*"
    for args, redirects in cmds:
        if redirects or not args or args[0] != "chmod":
            return False
        files = [a for a in args[1:] if not re.fullmatch(mode, a)]
        if files != [path]:
            return False
    return True


def _registered_paths(line: str) -> list[str] | None:
    """Paths a line registers as the runsc runtime, or None when the line does not register."""
    text = _norm(line.replace('"', " ").replace("'", " "))
    paths: list[str] = []
    registers = False
    for m in re.finditer(r"(?:^|[\s;&|(])(\S*runsc)\s+install\b", text):
        registers = True
        paths.append(m.group(1))
    if re.search(RUNSC_JSON, line):
        registers = True
        for tok in re.findall(r"[^\s{}\[\],=;|]+", text):
            if "runsc" in tok and tok[0] in "/$" and not tok.startswith(".runtimes"):
                paths.append(tok)
    return paths if registers else None


def _check_pinned_install(job: str) -> None:
    """The job downloads the pinned runsc, checks its sha512, then installs and registers it."""
    lines = _lines(job)
    steps_of = _step_of_lines(job)
    rel, sha = _pinned()
    text = "\n".join(lines)
    assert rel not in text and sha not in text, \
        f"{job}: the release or the hash is typed into ci.yml; read them from bootstrap.sh"
    rel_var = _assigned_from_bootstrap(lines, "RUNSC_RELEASE")
    sum_var = _assigned_from_bootstrap(lines, "RUNSC_SHA512")

    downloads = [i for i, ln in enumerate(lines) if re.search(r"\b(curl|wget)\b.*gvisor", ln)]
    assert downloads, f"{job}: runsc is not downloaded from the gVisor release bucket"
    assert len(downloads) == 1, \
        f"{job}: more than one gVisor download, only the checked one may exist: " \
        f"{[lines[i] for i in downloads]}"
    dl = downloads[0]
    url = re.search(r"gvisor/releases/release/\$\{?(\w+)\}?/x86_64/runsc\b", lines[dl])
    assert url, f"{job}: download is not .../release/<release>/x86_64/runsc: {lines[dl]}"
    assert url.group(1) == rel_var, f"{job}: URL release is not the pinned one: {lines[dl]}"
    out = re.search(r"(?:^|\s)-[a-zA-Z]*[oO]\s+\"?([^\"\s]+)\"?", lines[dl])
    assert out, f"{job}: the download is not written to a named file: {lines[dl]}"
    downloaded = _norm(out.group(1))
    assert "||" not in lines[dl] or "exit" in lines[dl], f"{job}: download failure is swallowed"

    chk = _first(lines, r"\bsha512sum\b[^\n]*(\s-c\b|--check)")
    assert chk is not None, f"{job}: the download is not verified with sha512sum -c"
    assert re.search(rf"\${{?{sum_var}\b", lines[chk]), \
        f"{job}: the check does not use the hash read from RUNSC_SHA512: {lines[chk]}"
    assert downloaded in _norm(lines[chk]), \
        f"{job}: the check is not on the downloaded file: {lines[chk]}"
    assert dl < chk, f"{job}: the check comes before the download"
    _assert_check_cannot_fail(job, lines[chk])

    step_no = steps_of[dl]
    assert steps_of[chk] == step_no, f"{job}: the download and the check are in different steps"
    _assert_step_lets_a_failure_stop(job, JOBS[job]["steps"][step_no])

    install_pat = r"^(?:sudo\s+)?(?:install|cp|mv|chmod)\b|\binstall\b\s*$|\brunsc\"?\s+install\b"
    early = next(
        (i for i, ln in enumerate(lines)
         if re.search(r"runsc|daemon\.json", ln) and re.search(install_pat, ln)
         and not _only_chmods_file(ln, downloaded)),
        None,
    )
    if early is not None:
        assert chk < early, \
            f"{job}: runsc is installed or registered before the sha512 check: {lines[early]!r}"

    # where the checked file goes: install/cp/mv lines after the check whose only source is it
    checked_dests: list[tuple[int, str]] = []
    for i in range(chk + 1, len(lines)):
        for target, name, srcs in _writes(lines[i]):
            if name in ("cp", "mv", "install") and srcs == [downloaded]:
                checked_dests.append((i, target))
    assert checked_dests, f"{job}: the checked runsc is never installed"
    for i, _target in checked_dests:
        assert steps_of[i] == step_no, f"{job}: the install is not in the step with the check"
    dests = _install_destinations(lines)
    runsc_dests = [d for d in dests if d.rsplit("/", 1)[-1].startswith("runsc")]
    for d in runsc_dests:
        assert d.rsplit("/", 1)[-1] == "runsc", \
            f"{job}: #50 rule, only `runsc` may be placed, got {d}"
    assert len(set(runsc_dests)) == len(runsc_dests), f"{job}: runsc is placed twice"
    kept = [t for _, t in checked_dests if "RUNNER_TEMP" not in t]
    assert kept, f"{job}: runsc is only kept in a temp dir: {[t for _, t in checked_dests]}"
    assert all(t.rsplit("/", 1)[-1] == "runsc" for t in kept), \
        f"{job}: the checked runsc is installed under another name: {kept}"

    # the registered runtime is the checked binary
    allowed = set(kept) | ({"runsc"} if "/usr/local/bin/runsc" in kept else set())
    registered = 0
    for i, ln in enumerate(lines):
        paths = _registered_paths(ln)
        if paths is None:
            continue
        registered += 1
        assert i > chk, f"{job}: registered before the sha512 check: {ln}"
        assert steps_of[i] == step_no, \
            f"{job}: registration is not in the step with the check: {ln}"
        assert paths, f"{job}: cannot see which runsc this line registers: {ln}"
        for p in paths:
            assert p in allowed, \
                f"{job}: registers {p}, which is not the checked binary (installed to {kept}): {ln}"
    assert registered, f"{job}: the pinned runsc is not registered as the Docker runsc runtime"

    # nothing rewrites the checked file or its destination after the check
    protected = {downloaded, *kept}
    for i in range(chk + 1, len(lines)):
        for target, name, srcs in _writes(lines[i]):
            if target not in protected:
                continue
            legit = name in ("cp", "mv", "install") and srcs == [downloaded]
            assert legit, f"{job}: {target} is rewritten after the check: {lines[i]}"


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
    checked = [t for ln in lines for t, n, s in _writes(ln) if n in ("cp", "mv", "install") and s]
    dests = [d for d in _install_destinations(lines) if d in checked]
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
