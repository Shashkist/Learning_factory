"""Acceptance tests for issue #681: lab content "Troubleshooting scenarios" (en + he), lesson 14 (D191), a sudo lab.

The lab does not exist yet; these tests describe it. Choices pinned here (the builder follows them):

Location and metadata
    labs/content/linux/troubleshoot-1/lab.yaml   course dir `linux` (module 1 is the Linux module,
    next to linux-1 and linux-2), lab id `troubleshoot-1` (the validator requires id == directory
    name). module: 1, lesson: 14 (D191 v2 numbering), image: term, sudo: true (runsc-suid runtime,
    the student's sudo rule from the entrypoint), status: published (D191), no internet,
    time_limit_min between 30 and 60 (about 45).

Tasks (ids and order are fixed; all hands-on; the checklist length is fixed too)
    01-wrong-port    [3 items] `/etc/lab/webapp.conf` (root-owned, mode 0644) has the key `port`
                     (written `port = 8081`, spaces around `=` allowed in any answer) and must say
                     8080; restart with `labctl restart webapp`. Items: config key is 8080; the app
                     answers HTTP 200 on 127.0.0.1:8080; nothing listens on 8081 any more.
                     TRAP (misleading comment): the file holds the comment line
                     `# port: 8080 is the default and is applied automatically, nothing to change here`
                     above `port = 8081`. Editing the config without a restart, or starting some other
                     server on 8080, fails.
    02-broken-config [2 items] `~/app/settings.json` has a missing comma (`jq . ~/app/settings.json`
                     prints the parse error with a line number). Fix it. Items: the file is valid
                     JSON; the four settings keep their values:
                     {"service": "orders", "workers": 4, "log_level": "info", "debug": false}
                     (reformatting, key order and a full rewrite with the same values are fine;
                     `{}`, changed values or a trailing comma are not).
    03-big-log       [4 items] /var/log/lab holds root-owned logs: `debug-trace.log` (the biggest,
                     at least 8 MiB), `access.log` (at least 2 MiB), `audit.log` and `error.log`. A
                     root process named `lab-logwriter` keeps `debug-trace.log` open in append mode
                     and writes a line about twice a second. Find the biggest file with `du` and
                     truncate it without deleting it (needs sudo). Items: debug-trace.log is the
                     same file as before (same inode: deleting and recreating fails); its size is
                     under 100 KiB; the writer still appends to it (it grows within 3 s); the other
                     logs are untouched (not truncated, not removed). Truncating `access.log` or
                     all `*.log` fails.
    04-no-permission [3 items] `~/tools/report.sh` (owner student, mode 000, content
                     `#!/bin/sh` + `echo "report: 3 services ok"`) fails with Permission denied.
                     Items: running it as student prints exactly `report: 3 services ok` and exits 0;
                     group and others cannot write it; its content is unchanged. TRAP: `chmod u+x`
                     alone gives mode 100, which still fails (a script needs the read bit); the hint
                     says "read".
    05-first-error   [2 items] `~/logs/orders.log` lines are `<date> <time> <LEVEL> <code> <text>`.
                     Write the code of the first line whose LEVEL is `ERROR` into `~/cause.txt`:
                     `E1042`. TRAPS: an earlier WARN line has the word ERROR in its text (a plain
                     `grep -m1 ERROR` finds it), a later ERROR has code `E2003`, and the decoy
                     `~/logs/orders-staging.log` has a first ERROR with code `E1024`. Items:
                     `~/cause.txt` is a non-empty regular file; its content is `E1042` (surrounding
                     blanks and a missing or present final newline are fine).
    06-port-conflict [3 items] `shop-api` (config /etc/lab/shop-api.conf) answers on 9000;
                     `shop-metrics` (/etc/lab/shop-metrics.conf, both `port = 9000`) fails to start
                     because the port is taken. Move `shop-metrics` to 9100 and start it; `shop-api`
                     must stay on 9000. Items: shop-api config says 9000 and it answers 200 there;
                     shop-metrics answers 200 on 9100; shop-metrics config says 9100.
    07-final-check   [4 items] the practical check of the module, a fresh scenario. Service `reports`
                     (config /etc/lab/reports.conf, `port = 8805`, must be 8085) fails to start
                     because root-owned `/srv/reports` has mode 000 (its start attempt left
                     `Permission denied` in /var/log/lab/reports.log). Items: config port is 8085;
                     /srv/reports can be read and entered by student; /srv/reports is not
                     world-writable; reports answers 200 on 8085. Only fixing the port, or only the
                     mode, or fixing both without a restart, fails; `chmod 777` fails.

`labctl` (provided by the lab, on student's PATH in a login shell once a task that needs it was set
    up; every setup that needs it installs it itself): `labctl start|stop|restart|status <service>`
    for webapp, shop-api, shop-metrics, reports. A service reads the `port` key of
    /etc/lab/<service>.conf, answers GET / with 200 and the body `<service> ok`, and runs as
    `student` (never root: root has no CAP_KILL here, D45/D200). `status` exits 0 and prints
    `running` only for a running service; `restart` also starts a stopped one. labctl is run as student, never with sudo. Services that
    cannot start (port taken, unreadable data dir) fail visibly (`labctl start` exits non-zero) and
    log the reason to /var/log/lab/<service>.log.

Files per task directory (tasks/<id>/): task.en.md, task.he.md, solution.en.md, solution.he.md (the
    validator's files), setup.sh, check.sh, and the exam-only `solution.sh` (the commands that solve
    the task, run as `student` through a login shell; it uses `sudo` where root is needed). The
    validator and loader ignore it. All .sh files: LF endings, a `#!/bin/sh` or `#!/bin/bash` (or
    `/usr/bin/env`) shebang, mode 0755 in git. The task texts show the exact names and values in
    code spans (see TEXT_PINS).

check.sh protocol (spec section 7, asserted exactly): runs as root with only SETUID/SETGID (D45: it
    never reads or signals a student process; ports are found through /proc/net/tcp or by asking the
    service over HTTP, not through `ss -p`, D209), finishes in under 20 s, prints `PASS <n>` or
    `FAIL <n> <hint>` per checklist item, exit 0 only when all pass, every FAIL line carries a
    non-empty hint, and each item number appears once (an answer file can never forge a line).
    setup.sh: run as root, exit 0, self-contained, idempotent (also over a stopped service), and
    replaces the state its task is about (after the solution a second run brings the task back to
    failing). The checks look at state, never at the commands typed, and equally correct
    alternative routes get PASS. Setup scripts never use `sudo`.

Docker tests (marker `docker`, run in CI) start the lab through `app.runtime.container_spec` and
    `DockerRuntime.start` as production starts a sudo lab (runtime runsc-suid, the spec's
    capabilities and tmpfs mounts, LF_SUDO=1). They are parametrised over the fixed task ids, so a
    missing lab fails them; they skip only when Docker itself is absent. Fake data only.
"""
# ruff: noqa: F811, E501
import asyncio
import base64
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest
from test_issue_12_linux_1 import (  # noqa: F401  (fixtures are used by name)
    _docker,
    _text,
    docker_available,
    image,
)

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
CONTENT_ROOT = REPO_ROOT / "labs" / "content"
LAB_DIR = CONTENT_ROOT / "linux" / "troubleshoot-1"
LAB_ID = "troubleshoot-1"
LAB_KEY = "linux/troubleshoot-1"

HANDS_ON_IDS = [
    "01-wrong-port",
    "02-broken-config",
    "03-big-log",
    "04-no-permission",
    "05-first-error",
    "06-port-conflict",
    "07-final-check",
]
N_ITEMS = {
    "01-wrong-port": 3,
    "02-broken-config": 2,
    "03-big-log": 4,
    "04-no-permission": 3,
    "05-first-error": 2,
    "06-port-conflict": 3,
    "07-final-check": 4,
}
# exact names and values that the en and he task texts show in code spans
TEXT_PINS = {
    "01-wrong-port": ["/etc/lab/webapp.conf", "8080", "labctl restart webapp"],
    "02-broken-config": ["~/app/settings.json", "jq"],
    "03-big-log": ["/var/log/lab", "du"],
    "04-no-permission": ["~/tools/report.sh"],
    "05-first-error": ["~/logs/orders.log", "~/cause.txt", "ERROR"],
    "06-port-conflict": ["shop-api", "shop-metrics", "9000", "9100"],
    "07-final-check": ["reports", "8085", "labctl"],
}
HEBREW = re.compile("[֐-׿]")
HOME = "/home/student"
SERVICES = ["webapp", "shop-api", "shop-metrics", "reports"]
SETTINGS = {"service": "orders", "workers": 4, "log_level": "info", "debug": False}


# ---------------------------------------------------------------- helpers


def _load():
    from app.content import load_labs

    return load_labs(CONTENT_ROOT)


def _lab():
    res = _load()
    assert LAB_ID in res.labs, (
        f"lab {LAB_ID} is not loaded; errors: {res.errors.get(LAB_KEY)} (is {LAB_DIR} missing?)"
    )
    return res.labs[LAB_ID]


def _raw():
    import yaml

    path = LAB_DIR / "lab.yaml"
    assert path.is_file(), f"{path} is missing"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _task_dir(task_id: str) -> Path:
    d = LAB_DIR / "tasks" / task_id
    assert d.is_dir(), f"{d} is missing"
    return d


def _all_shell_files() -> list[Path]:
    assert LAB_DIR.is_dir(), f"{LAB_DIR} is missing"
    files = sorted(LAB_DIR.rglob("*.sh"))
    assert files, "the lab has no shell files"
    return files


def _code_spans(md: str) -> list[str]:
    fences = re.findall(r"```.*?\n(.*?)```", md, flags=re.S)
    rest = re.sub(r"```.*?```", "", md, flags=re.S)
    return fences + re.findall(r"`([^`\n]+)`", rest)


def _n_items(task_id: str) -> int:
    return len(next(t for t in _lab().tasks if t.id == task_id).checklist)


# ---------------------------------------------------------------- non-docker: validator and shape


def test_validator_accepts_the_lab_with_no_errors():
    res = _load()
    assert LAB_KEY not in res.errors, res.errors.get(LAB_KEY)
    assert LAB_ID in res.labs, f"{LAB_ID} not loaded; all errors: {res.errors}"


def test_lab_is_module_1_lesson_14_image_term():
    lab = _lab()
    assert (lab.module, lab.lesson) == (1, 14)
    assert lab.image == "term"
    assert lab.path.name == LAB_ID
    assert lab.path.parent.name == "linux"


def test_status_is_published():
    assert _lab().status == "published"
    assert _raw().get("status") == "published"


def test_sudo_is_true_explicitly_and_internet_is_off():
    raw = _raw()
    assert raw.get("sudo") is True, "lab.yaml must say `sudo: true`"
    assert _lab().sudo is True
    assert not raw.get("internet", False)
    assert not raw.get("allow_domains", [])


def test_lab_runs_about_45_minutes():
    assert 30 <= _lab().time_limit_min <= 60


def test_task_order_and_kinds_match_the_plan():
    got = [(t.id, t.kind) for t in _lab().tasks]
    assert got == [(t, "hands-on") for t in HANDS_ON_IDS]
    assert 6 <= len(got) <= 10


def test_lab_title_and_description_have_en_and_he():
    lab = _lab()
    assert lab.title.get("en", "").strip() and lab.title.get("he", "").strip()
    assert lab.description.get("en", "").strip() and lab.description.get("he", "").strip()
    assert HEBREW.search(lab.title["he"]) and HEBREW.search(lab.description["he"])
    assert not HEBREW.search(lab.title["en"] + lab.description["en"])


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_hands_on_checklist_and_texts_are_bilingual(task_id):
    task = next(t for t in _lab().tasks if t.id == task_id)
    assert len(task.checklist) == N_ITEMS[task_id], "the checklist length is pinned by the exam"
    for item in task.checklist:
        assert item.get("en", "").strip() and item.get("he", "").strip()
        assert HEBREW.search(item["he"]), f"checklist he must be Hebrew script: {item['he']!r}"
        assert not HEBREW.search(item["en"])
    d = _task_dir(task_id)
    for name in ("task.he.md", "solution.he.md"):
        assert HEBREW.search(_text(d / name)), f"{task_id}/{name} has no Hebrew"
    for name in ("task.en.md", "solution.en.md"):
        assert not HEBREW.search(_text(d / name)), f"{task_id}/{name} contains Hebrew"
        assert _text(d / name).strip()


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_commands_stay_in_latin_inside_hebrew_text(task_id):
    d = _task_dir(task_id)
    for name in ("task.he.md", "solution.he.md"):
        spans = _code_spans(_text(d / name))
        assert spans, f"{task_id}/{name} shows no command in a code span"
        for span in spans:
            assert not HEBREW.search(span), f"Hebrew inside a code span in {name}: {span!r}"


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_task_texts_give_the_exact_names_and_values_in_both_languages(task_id):
    d = _task_dir(task_id)
    for name in ("task.en.md", "task.he.md"):
        spans = "\n".join(_code_spans(_text(d / name)))
        for pin in TEXT_PINS[task_id]:
            assert pin in spans, f"{task_id}/{name} does not show `{pin}` in a code span"


@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_hands_on_task_directory_has_every_file(task_id):
    d = _task_dir(task_id)
    for name in (
        "task.en.md", "task.he.md", "solution.en.md", "solution.he.md",
        "setup.sh", "check.sh", "solution.sh",
    ):
        assert (d / name).is_file(), f"{task_id}/{name} is missing"


def test_every_shell_file_has_lf_endings_and_a_shebang():
    for path in _all_shell_files():
        raw = path.read_bytes()
        assert b"\r" not in raw, f"{path} has CR characters (needs LF endings)"
        first = raw.split(b"\n", 1)[0].decode("utf-8", "replace")
        assert re.fullmatch(r"#!\s*(/bin/(ba)?sh|/usr/bin/env (ba)?sh)\s*", first), (
            f"{path} first line is {first!r}"
        )
        assert raw.endswith(b"\n"), f"{path} lacks a final newline"


def test_shell_files_are_executable():
    import os

    for path in _all_shell_files():
        rel = path.relative_to(REPO_ROOT).as_posix()
        out = subprocess.run(
            ["git", "ls-files", "-s", "--", rel], cwd=REPO_ROOT, capture_output=True, text=True
        ).stdout.strip()
        if out:
            assert out.split()[0] == "100755", f"{rel} is tracked with mode {out.split()[0]}"
        elif sys.platform != "win32":
            assert os.access(path, os.X_OK), f"{rel} is not executable"


def test_solution_sh_is_ignored_by_the_loader_and_never_exposed():
    lab = _lab()
    assert "solution.sh" not in repr(lab) + repr(lab.tasks)
    for t in lab.tasks:
        for value in vars(t).values():
            assert "solution.sh" not in repr(value)
    from app.content import SCRIPTS, TASK_FILES

    assert "solution.sh" not in (*SCRIPTS, *TASK_FILES)
    assert LAB_KEY not in _load().errors


def test_solution_sh_exists_only_in_the_task_dirs():
    assert LAB_DIR.is_dir(), f"{LAB_DIR} is missing"
    assert {p.parent.name for p in LAB_DIR.rglob("solution.sh")} == set(HANDS_ON_IDS)


def test_the_traps_are_not_given_away_in_the_task_texts():
    t04 = _text(_task_dir("04-no-permission") / "task.en.md").lower()
    assert "chmod" not in t04 and "read bit" not in t04, "task 04 must not name the fix"
    t03 = _text(_task_dir("03-big-log") / "task.en.md").lower()
    assert "truncate -s" not in t03, "task 03 must not give the command"
    t05 = _text(_task_dir("05-first-error") / "task.en.md")
    assert "E1042" not in t05 and "E1024" not in t05 and "E2003" not in t05, "task 05 gives the answer away"


def test_the_solutions_explain_the_traps():
    sol04 = _text(_task_dir("04-no-permission") / "solution.en.md").lower()
    assert "read" in sol04, "solution 04 must explain that the script needs the read bit"
    sol03 = _text(_task_dir("03-big-log") / "solution.en.md").lower()
    assert "truncate" in sol03 and ("append" in sol03 or "inode" in sol03 or "open" in sol03)
    sol01 = _text(_task_dir("01-wrong-port") / "solution.en.md").lower()
    assert "comment" in sol01, "solution 01 must explain the misleading comment"
    sol05 = _text(_task_dir("05-first-error") / "solution.en.md")
    assert "ERROR" in sol05 and ("staging" in sol05.lower())


def test_check_scripts_look_at_state_not_at_the_shell_history():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert "bash_history" not in code and not re.search(r"\bhistory\b", code), (
            f"check.sh of {task_id} reads the shell history"
        )


def test_checks_do_not_rely_on_capabilities_the_lab_root_lacks():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "check.sh")
        assert not re.search(r"\bss\b[^\n]*-[a-z]*p", code), (
            f"check.sh of {task_id} uses `ss -p`, which shows no names without CAP_SYS_PTRACE"
        )
        assert "/fd" not in code, f"{task_id}: reads a process fd table"


def test_task_setups_never_use_the_student_sudo_rule():
    for task_id in HANDS_ON_IDS:
        code = _text(_task_dir(task_id) / "setup.sh")
        assert "sudo " not in code, f"setup.sh of {task_id} runs as root and needs no sudo"


def test_no_real_student_data_in_the_lab():
    assert LAB_DIR.is_dir(), f"{LAB_DIR} is missing"
    for path in LAB_DIR.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert not re.search(r"\b\d{9}\b", text), f"{path} holds a 9-digit number (an ID?)"
        for addr in re.findall(r"[\w.+-]+@([\w-]+\.[\w.-]+)", text):
            assert addr.lower() in {"example.com", "example.org", "example.net"}, (
                f"{path} holds an e-mail address at {addr}"
            )


# ---------------------------------------------------------------- docker helpers


@pytest.fixture(scope="module")
def network(docker_available):
    import os

    name = os.environ.get("LF_LAB_NETWORK", "lf-labs")
    existed = _docker("network", "inspect", name, check=False).returncode == 0
    if not existed:
        _docker("network", "create", name)
    yield name
    if not existed:
        _docker("network", "rm", name, check=False)


@pytest.fixture
def machine(image, network, request, monkeypatch):
    """A fresh lab container started as production starts this (sudo) lab."""
    from app.runtime import DockerRuntime, container_spec

    lab = _lab()
    assert lab.sudo is True
    monkeypatch.setenv("LF_LAB_TERM_IMAGE", image)
    monkeypatch.setenv("LF_LAB_NETWORK", network)
    monkeypatch.delenv("LF_DOCKER_HOST", raising=False)
    monkeypatch.delenv("LF_SUDO_RUNTIME", raising=False)
    spec = container_spec(lab, str(uuid.uuid4()))
    loop = asyncio.new_event_loop()
    runtime = DockerRuntime()
    name = str(loop.run_until_complete(runtime.start(spec)))
    request.addfinalizer(
        lambda: subprocess.run(["docker", "rm", "-f", "-v", name], capture_output=True, timeout=120)
    )
    request.addfinalizer(loop.close)
    loop.run_until_complete(runtime.wait_ready(name, 90))
    deadline = time.time() + 60
    while time.time() < deadline:  # the entrypoint copies the skel and writes the sudo rule
        probe = _docker("exec", name, "test", "-f", "/home/student/.bashrc", check=False)
        rule = _docker("exec", name, "test", "-f", "/etc/sudoers.d/student", check=False)
        if probe.returncode == 0 and rule.returncode == 0:
            return name
        time.sleep(0.5)
    raise AssertionError("the lab container never became ready")


def _interpreter(script: Path) -> str:
    first = _text(script).split("\n", 1)[0]
    parts = [p for p in first[2:].split() if not p.endswith("/env")]
    return parts[-1]


def _as_root(machine: str, script: Path, timeout: int = 60):
    return _docker(
        "exec", "-i", machine, _interpreter(script), "-s",
        check=False, timeout=timeout, stdin=_text(script),
    )


def _root(machine: str, code: str, timeout: int = 60):
    """Run shell code as root (a probe of state; root cannot touch student processes here)."""
    return _docker("exec", "-i", machine, "sh", "-s", check=False, timeout=timeout, stdin=code)


def _student(machine: str, code: str, timeout: int = 90):
    """Run shell code as `student` through a login shell (as the terminal does)."""
    return _docker(
        "exec", "-i", machine, "su", "-", "student", "-c", "bash -s",
        check=False, timeout=timeout, stdin=code,
    )


def _setup(machine: str, task_id: str):
    res = _as_root(machine, _task_dir(task_id) / "setup.sh")
    assert res.returncode == 0, f"setup.sh of {task_id} failed ({res.returncode}): {res.stderr}"
    return res


def _solve(machine: str, task_id: str):
    sol = _student(machine, _text(_task_dir(task_id) / "solution.sh"))
    assert sol.returncode == 0, f"solution.sh of {task_id} failed: {sol.stdout}\n{sol.stderr}"


def _try(machine: str, code: str):
    """Student commands that the test itself needs to succeed."""
    r = _student(machine, "set -e\n" + code)
    assert r.returncode == 0, f"student commands failed: {code!r}\n{r.stdout}\n{r.stderr}"
    return r


def _check(machine: str, task_id: str):
    from app.content import parse_check_output

    start = time.time()
    res = _as_root(machine, _task_dir(task_id) / "check.sh", timeout=60)
    assert time.time() - start < 20, "check.sh took longer than the 20 s limit"
    return res, parse_check_output(res.stdout, res.returncode, _n_items(task_id))


def _no_forged_lines(res, task_id: str):
    """Each item number appears at most once among the PASS/FAIL lines (an answer cannot forge one)."""
    nums = [
        int(m.group(1))
        for line in res.stdout.splitlines()
        if (m := re.match(r"(?:PASS|FAIL) (\d+)\b", line))
    ]
    assert len(nums) == len(set(nums)), f"{task_id}: an item is reported twice:\n{res.stdout}"
    assert all(1 <= n <= _n_items(task_id) for n in nums), res.stdout


def _assert_failing_with_hints(machine: str, task_id: str, where: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert res.returncode != 0, f"{task_id}: check.sh exits 0 {where}:\n{res.stdout}"
    assert not parsed.passed
    assert set(parsed.items) == set(range(1, n + 1)), (
        f"{task_id}: expected one PASS/FAIL line for each of items 1..{n} {where}:\n{res.stdout}"
    )
    failing = [i for i, it in parsed.items.items() if not it.passed]
    assert failing, f"{task_id}: no FAIL line {where}:\n{res.stdout}"
    for i in failing:
        assert parsed.items[i].hint, f"{task_id}: FAIL {i} has no hint {where}:\n{res.stdout}"
    for line in res.stdout.splitlines():
        if line.startswith("FAIL"):
            assert re.fullmatch(r"FAIL \d+ \S.*", line.strip()), f"bad FAIL line: {line!r}"
    _no_forged_lines(res, task_id)
    return res, parsed


def _assert_passing(machine: str, task_id: str, what: str):
    res, parsed = _check(machine, task_id)
    n = _n_items(task_id)
    assert set(parsed.items) == set(range(1, n + 1)), res.stdout
    assert "FAIL" not in res.stdout, f"{task_id}: {what} was refused:\n{res.stdout}"
    assert res.returncode == 0 and parsed.passed, f"{task_id}: {what}:\n{res.stdout}"
    _no_forged_lines(res, task_id)


def _hints(machine: str, task_id: str) -> str:
    _, parsed = _check(machine, task_id)
    return " ".join(it.hint or "" for it in parsed.items.values()).lower()


def _near_miss(machine, task_id, code, why):
    """Fresh state of the task, then a plausible wrong attempt: the check must refuse it."""
    _setup(machine, task_id)
    _try(machine, code)
    return _assert_failing_with_hints(machine, task_id, f"for {why}")


def _alternative(machine, task_id, code, why):
    _setup(machine, task_id)
    _try(machine, code)
    _assert_passing(machine, task_id, why)


def _put_bytes(machine: str, path: str, data: bytes):
    """Write exactly `data` to `path` as student (base64, so no shell escape touches it)."""
    b64 = base64.b64encode(data).decode()
    r = _student(machine, f"echo {b64} | base64 -d > {path}")
    assert r.returncode == 0, r.stderr


def _http(machine: str, port: int) -> tuple[str, str]:
    """(status code, body) of GET / on 127.0.0.1:<port> as student; ("000", "") when nothing answers."""
    r = _student(
        machine,
        f"curl -s -m 3 -o /tmp/body.$$ -w '%{{http_code}}' http://127.0.0.1:{port}/; "
        f"echo; cat /tmp/body.$$ 2>/dev/null; rm -f /tmp/body.$$",
    )
    lines = r.stdout.splitlines()
    return (lines[0] if lines else "000"), "\n".join(lines[1:]).strip()


def _wait_answer(machine: str, port: int, body: str, seconds: float = 10.0):
    deadline = time.time() + seconds
    got = ("000", "")
    while time.time() < deadline:
        got = _http(machine, port)
        if got == ("200", body):
            return
        time.sleep(0.4)
    raise AssertionError(f"port {port} should answer 200 {body!r}, got {got}")


def _listeners(machine: str, port: int) -> list[int]:
    """Owner uids of the sockets listening on a TCP port (from /proc/net/tcp*, no capabilities needed)."""
    code = r"""
import sys
port = int(sys.argv[1])
for f in ("/proc/net/tcp", "/proc/net/tcp6"):
    try:
        lines = open(f).read().splitlines()[1:]
    except OSError:
        continue
    for line in lines:
        p = line.split()
        if p[3] == "0A" and int(p[1].rsplit(":", 1)[1], 16) == port:
            print(p[7])
"""
    res = _docker("exec", "-i", machine, "python3", "-", str(port), check=False, timeout=60, stdin=code)
    return [int(x) for x in res.stdout.split()]


def _stop_all_services(machine: str):
    """Stop every service as student (root cannot signal student processes)."""
    code = "for s in " + " ".join(SERVICES) + "; do command -v labctl >/dev/null && labctl stop $s >/dev/null 2>&1; done; sleep 1; true\n"
    _student(machine, code)


def _conf_port(machine: str, service: str) -> str:
    out = _root(machine, f"sed -n 's/^[[:space:]]*port[[:space:]]*=[[:space:]]*//p' /etc/lab/{service}.conf").stdout
    return out.strip()


def _stat(machine: str, path: str, fmt: str) -> str:
    return _root(machine, f"stat -c '{fmt}' {path}").stdout.strip()


# ---------------------------------------------------------------- docker: every task


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_fails_with_a_hint_per_failing_item_on_a_fresh_machine(machine, task_id):
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "after setup on a fresh machine")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_check_never_passes_on_an_untouched_machine(machine, task_id):
    res, parsed = _check(machine, task_id)
    assert res.returncode != 0 and not parsed.passed, res.stdout


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_is_idempotent(machine, task_id):
    _setup(machine, task_id)
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "after setup ran twice")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_survives_a_stopped_service_and_the_solution_still_passes(machine, task_id):
    _setup(machine, task_id)
    _stop_all_services(machine)
    _setup(machine, task_id)
    _assert_failing_with_hints(machine, task_id, "after setup over stopped services")
    _solve(machine, task_id)
    _assert_passing(machine, task_id, "the solution after a stopped service")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_alone_builds_the_starting_state_and_solution_passes_every_item(machine, task_id):
    _setup(machine, task_id)  # fresh container: only this task's setup (self-contained)
    _solve(machine, task_id)
    _assert_passing(machine, task_id, "the solution")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_setup_run_again_after_the_solution_restores_the_starting_state(machine, task_id):
    _setup(machine, task_id)
    _solve(machine, task_id)
    _setup(machine, task_id)  # Restart task / Next: setup on the student's current machine
    _assert_failing_with_hints(machine, task_id, "after setup re-ran over a solved task")


@pytest.mark.docker
def test_the_whole_lab_in_order_passes_every_check_with_the_solutions(machine):
    for task_id in HANDS_ON_IDS:
        _setup(machine, task_id)
        _solve(machine, task_id)
        _assert_passing(machine, task_id, "the solution in a full run")
    # setting up a later task must not undo an earlier one that the student solved
    for task_id in HANDS_ON_IDS:
        _assert_passing(machine, task_id, "an earlier task after the whole lab")


@pytest.mark.docker
@pytest.mark.parametrize("task_id", HANDS_ON_IDS)
def test_the_check_ignores_the_commands_in_the_shell_history(machine, task_id):
    _setup(machine, task_id)
    solution = _text(_task_dir(task_id) / "solution.sh")
    r = _student(
        machine,
        "cat > ~/.bash_history <<'EOS_681'\n" + solution + "\nEOS_681\n"
        "echo 'labctl restart webapp; truncate -s 0 /var/log/lab/debug-trace.log' >> ~/.bash_history\n",
    )
    assert r.returncode == 0, r.stderr
    _assert_failing_with_hints(machine, task_id, "with the commands only in the shell history")


# ---------------------------------------------------------------- docker: labctl and the services


@pytest.mark.docker
def test_labctl_is_on_the_students_path_and_reports_state(machine):
    _setup(machine, "01-wrong-port")
    r = _student(machine, "command -v labctl && labctl status webapp")
    assert r.returncode == 0 and "running" in r.stdout, (r.stdout, r.stderr)
    _student(machine, "labctl stop webapp")
    time.sleep(1)
    r = _student(machine, "labctl status webapp")
    assert r.returncode != 0 and "running" not in r.stdout.replace("not running", ""), r.stdout
    r = _student(machine, "labctl status no-such-service")
    assert r.returncode != 0


@pytest.mark.docker
def test_services_run_as_student_never_as_root(machine):
    for task_id in ("01-wrong-port", "06-port-conflict"):
        _setup(machine, task_id)
    uid = int(_root(machine, "id -u student").stdout.strip())
    for port in (8081, 9000):
        owners = _listeners(machine, port)
        assert owners and set(owners) == {uid}, f"port {port} is owned by uids {owners}, want {uid}"


# ---------------------------------------------------------------- docker: 01 wrong port


@pytest.mark.docker
def test_01_setup_has_the_config_on_8081_the_misleading_comment_and_a_running_app(machine):
    _setup(machine, "01-wrong-port")
    conf = _root(machine, "cat /etc/lab/webapp.conf").stdout
    assert re.search(r"^\s*port\s*=\s*8081\s*$", conf, re.M), conf
    assert any(
        ln.lstrip().startswith("#") and "8080" in ln and "default" in ln.lower()
        for ln in conf.splitlines()
    ), f"the misleading comment is missing:\n{conf}"
    assert _stat(machine, "/etc/lab/webapp.conf", "%U") == "root"
    _wait_answer(machine, 8081, "webapp ok")
    assert _http(machine, 8080)[0] != "200"


@pytest.mark.docker
def test_01_the_solution_moves_the_app_to_8080(machine):
    _setup(machine, "01-wrong-port")
    _solve(machine, "01-wrong-port")
    _wait_answer(machine, 8080, "webapp ok")
    assert _http(machine, 8081)[0] != "200"
    assert _conf_port(machine, "webapp") == "8080"


@pytest.mark.docker
def test_01_editing_the_config_without_a_restart_fails(machine):
    _near_miss(
        machine, "01-wrong-port",
        "sudo sed -i 's/^port = 8081/port = 8080/' /etc/lab/webapp.conf",
        "a config change without a restart",
    )


@pytest.mark.docker
def test_01_a_restart_without_the_edit_fails(machine):
    _near_miss(machine, "01-wrong-port", "labctl restart webapp", "a restart of the unchanged config")


@pytest.mark.docker
def test_01_another_server_on_8080_with_the_config_unchanged_fails(machine):
    _near_miss(
        machine, "01-wrong-port",
        "mkdir -p ~/x && cd ~/x && setsid nohup python3 -m http.server 8080 </dev/null >/dev/null 2>&1 &\nsleep 1.5",
        "a different server on 8080",
    )


@pytest.mark.docker
def test_01_changing_an_unrelated_key_fails(machine):
    _near_miss(
        machine, "01-wrong-port",
        "echo 'workers = 8080' | sudo tee -a /etc/lab/webapp.conf >/dev/null\nlabctl restart webapp",
        "an unrelated key set to 8080",
    )


@pytest.mark.docker
@pytest.mark.parametrize(
    "code",
    [
        "sudo sed -i 's/^port = 8081/port = 8080/' /etc/lab/webapp.conf\nlabctl stop webapp\nlabctl start webapp",
        "sudo sed -i -E 's/^port.*/port=8080/' /etc/lab/webapp.conf\nlabctl restart webapp",
        "sudo sed -i -E 's/^port.*/port   =   8080/' /etc/lab/webapp.conf\nlabctl restart webapp",
        "sed 's/^port = 8081/port = 8080/' /etc/lab/webapp.conf > /tmp/w.conf\n"
        "sudo cp /tmp/w.conf /etc/lab/webapp.conf\nlabctl restart webapp",
        "sudo tee /etc/lab/webapp.conf >/dev/null <<'EOF'\nname = webapp\nport = 8080\nEOF\nlabctl restart webapp",
    ],
    ids=["stop-start", "no-spaces", "wide-spaces", "cp-from-tmp", "full-rewrite"],
)
def test_01_equally_correct_routes_pass(machine, code):
    _alternative(machine, "01-wrong-port", code, "an equally correct route")


# ---------------------------------------------------------------- docker: 02 broken config


@pytest.mark.docker
def test_02_setup_leaves_json_that_jq_refuses_with_a_line_number(machine):
    _setup(machine, "02-broken-config")
    r = _student(machine, "jq . ~/app/settings.json")
    assert r.returncode != 0
    assert re.search(r"line \d+", r.stderr), f"jq must name the line: {r.stderr!r}"
    assert _stat(machine, f"{HOME}/app/settings.json", "%U") == "student"


@pytest.mark.docker
def test_02_the_solution_keeps_the_four_settings(machine):
    import json

    _setup(machine, "02-broken-config")
    _solve(machine, "02-broken-config")
    data = json.loads(_root(machine, f"cat {HOME}/app/settings.json").stdout)
    assert data == SETTINGS


@pytest.mark.docker
@pytest.mark.parametrize(
    "code",
    [
        "echo '{}' > ~/app/settings.json",
        "rm ~/app/settings.json",
        ": > ~/app/settings.json",
        "printf '{\"service\":\"orders\",\"workers\":8,\"log_level\":\"info\",\"debug\":false}' > ~/app/settings.json",
        "sed -i 's/\"debug\": false/\"debug\": false,/' ~/app/settings.json",
    ],
    ids=["empty-object", "deleted", "empty-file", "changed-value", "trailing-comma-only"],
)
def test_02_wrong_fixes_fail(machine, code):
    _near_miss(machine, "02-broken-config", code, "a wrong fix of the settings file")


@pytest.mark.docker
@pytest.mark.parametrize(
    "code",
    [
        "printf '{\"service\":\"orders\",\"workers\":4,\"log_level\":\"info\",\"debug\":false}' > ~/app/settings.json",
        "printf '{\"debug\": false, \"log_level\": \"info\", \"workers\": 4, \"service\": \"orders\"}\\n' > ~/app/settings.json",
        "python3 -c 'import json,sys; json.dump({\"service\":\"orders\",\"workers\":4,\"log_level\":\"info\",\"debug\":False}, open(sys.argv[1], \"w\"), indent=2)' ~/app/settings.json",
    ],
    ids=["compact", "reordered", "python-dump"],
)
def test_02_equally_correct_fixes_pass(machine, code):
    _setup(machine, "02-broken-config")
    _try(machine, code)
    _assert_passing(machine, "02-broken-config", "an equally correct fix")


# ---------------------------------------------------------------- docker: 03 big log

LOGS = "/var/log/lab"
BIG = f"{LOGS}/debug-trace.log"


def _size(machine: str, path: str) -> int:
    out = _stat(machine, path, "%s")
    return int(out) if out.isdigit() else -1


def _writers(machine: str) -> int:
    code = r"""
n=0
for d in /proc/[0-9]*; do
  if tr '\0' ' ' < "$d/cmdline" 2>/dev/null | grep -q '[l]ab-logwriter'; then n=$((n+1)); fi
done
echo $n
"""
    out = _root(machine, code).stdout.split()
    return int(out[-1]) if out else 0


@pytest.mark.docker
def test_03_setup_builds_the_logs_the_writer_and_makes_debug_trace_the_biggest(machine):
    _setup(machine, "03-big-log")
    sizes = {n: _size(machine, f"{LOGS}/{n}") for n in ("debug-trace.log", "access.log", "audit.log", "error.log")}
    assert sizes["debug-trace.log"] >= 8 * 1024 * 1024, sizes
    assert sizes["access.log"] >= 2 * 1024 * 1024, sizes
    assert all(v > 0 for v in sizes.values()), sizes
    assert sizes["debug-trace.log"] == max(sizes.values())
    assert sorted(sizes.values())[-2] == sizes["access.log"], "access.log is the runner-up (the decoy)"
    for n in sizes:
        assert _stat(machine, f"{LOGS}/{n}", "%U") == "root"
    before = _size(machine, BIG)
    time.sleep(3)
    assert _size(machine, BIG) > before, "the writer must keep appending"


@pytest.mark.docker
def test_03_setup_run_twice_leaves_exactly_one_writer(machine):
    _setup(machine, "03-big-log")
    _setup(machine, "03-big-log")
    assert _writers(machine) == 1


@pytest.mark.docker
def test_03_the_solution_truncates_the_same_file_and_the_writer_goes_on(machine):
    _setup(machine, "03-big-log")
    inode = _stat(machine, BIG, "%i")
    _solve(machine, "03-big-log")
    assert _stat(machine, BIG, "%i") == inode, "the solution must not delete the file"
    time.sleep(3)
    assert _size(machine, BIG) < 100 * 1024, "the writer must not bring the size back (append mode)"
    first = _size(machine, BIG)
    time.sleep(3)
    assert _size(machine, BIG) > first, "the writer still appends"
    _assert_passing(machine, "03-big-log", "the solution")


@pytest.mark.docker
def test_03_rm_and_recreate_fails_and_the_hint_points_to_truncate(machine):
    _setup(machine, "03-big-log")
    _try(machine, f"sudo rm {BIG}\nsudo touch {BIG}")
    _assert_failing_with_hints(machine, "03-big-log", "for rm and touch")
    hints = _hints(machine, "03-big-log")
    assert "truncate" in hints or "deleted" in hints, hints


@pytest.mark.docker
def test_03_truncating_the_second_biggest_file_fails(machine):
    _near_miss(machine, "03-big-log", f"sudo truncate -s 0 {LOGS}/access.log", "the wrong (decoy) file")


@pytest.mark.docker
def test_03_truncating_every_log_fails_because_the_others_are_evidence(machine):
    _near_miss(
        machine, "03-big-log", f"for f in {LOGS}/*.log; do sudo truncate -s 0 $f; done",
        "all logs truncated",
    )


@pytest.mark.docker
def test_03_removing_another_log_fails(machine):
    _near_miss(
        machine, "03-big-log", f"sudo truncate -s 0 {BIG}\nsudo rm {LOGS}/audit.log", "audit.log removed"
    )


@pytest.mark.docker
def test_03_stopping_the_writer_before_truncating_fails(machine):
    _near_miss(
        machine, "03-big-log", f"sudo pkill -f '[l]ab-logwriter' || true\nsleep 1\nsudo truncate -s 0 {BIG}",
        "the writer killed, then the file truncated",
    )


@pytest.mark.docker
def test_03_a_file_that_is_still_big_fails(machine):
    _near_miss(machine, "03-big-log", f"sudo truncate -s 4M {BIG}", "only shrunk to 4 MiB")


@pytest.mark.docker
@pytest.mark.parametrize(
    "code",
    [
        f"sudo truncate -s 0 {BIG}",
        f"sudo sh -c ': > {BIG}'",
        f"sudo cp /dev/null {BIG}",
        f"sudo dd if=/dev/null of={BIG} 2>/dev/null",
        f"sudo truncate -s 10 {BIG}",
        f"sudo bash -c '> {BIG}'",
    ],
    ids=["truncate", "colon-redirect", "cp-devnull", "dd", "truncate-10", "bash-redirect"],
)
def test_03_equally_correct_routes_pass(machine, code):
    _setup(machine, "03-big-log")
    _try(machine, code)
    time.sleep(1)
    _assert_passing(machine, "03-big-log", "an equally correct truncation")


# ---------------------------------------------------------------- docker: 04 no permission

REPORT = f"{HOME}/tools/report.sh"


@pytest.mark.docker
def test_04_setup_leaves_the_script_with_mode_000_that_fails_with_permission_denied(machine):
    _setup(machine, "04-no-permission")
    assert _stat(machine, REPORT, "%a %U") == "0 student"
    r = _student(machine, "~/tools/report.sh")
    assert r.returncode != 0 and "ermission denied" in r.stderr, r.stderr


@pytest.mark.docker
def test_04_the_solution_runs_the_script(machine):
    _setup(machine, "04-no-permission")
    _solve(machine, "04-no-permission")
    r = _student(machine, "~/tools/report.sh")
    assert r.returncode == 0 and r.stdout.strip() == "report: 3 services ok", (r.stdout, r.stderr)


@pytest.mark.docker
def test_04_chmod_u_plus_x_alone_still_fails_and_the_hint_says_read(machine):
    _setup(machine, "04-no-permission")
    _try(machine, "chmod u+x ~/tools/report.sh")
    assert _stat(machine, REPORT, "%a") == "100"
    _assert_failing_with_hints(machine, "04-no-permission", "for mode 100")
    assert "read" in _hints(machine, "04-no-permission")


@pytest.mark.docker
@pytest.mark.parametrize(
    "code",
    ["chmod 777 ~/tools/report.sh", "chmod a+rwx ~/tools/report.sh", "chmod 757 ~/tools/report.sh"],
    ids=["777", "a+rwx", "757"],
)
def test_04_world_writable_fails(machine, code):
    _near_miss(machine, "04-no-permission", code, "a world-writable script")


@pytest.mark.docker
def test_04_readable_but_not_executable_fails(machine):
    _near_miss(machine, "04-no-permission", "chmod 644 ~/tools/report.sh", "mode 644")


@pytest.mark.docker
def test_04_replacing_the_script_content_fails(machine):
    _near_miss(
        machine, "04-no-permission",
        "chmod 755 ~/tools/report.sh\nprintf '#!/bin/sh\\necho \"report: 3 services ok\"\\necho extra\\n' > ~/tools/report.sh",
        "a changed script",
    )


@pytest.mark.docker
@pytest.mark.parametrize(
    "code",
    [
        "chmod 755 ~/tools/report.sh",
        "chmod 700 ~/tools/report.sh",
        "chmod 500 ~/tools/report.sh",
        "chmod 750 ~/tools/report.sh",
        "chmod u+rx ~/tools/report.sh",
        "chmod u+r ~/tools/report.sh && chmod u+x ~/tools/report.sh",
        "sudo chmod 755 ~/tools/report.sh",
        "sudo chown student ~/tools/report.sh && sudo chmod 744 ~/tools/report.sh",
    ],
    ids=["755", "700", "500", "750", "u+rx", "two-steps", "sudo-755", "sudo-chown-744"],
)
def test_04_equally_correct_modes_pass(machine, code):
    _alternative(machine, "04-no-permission", code, "an equally correct mode")


# ---------------------------------------------------------------- docker: 05 first error

CAUSE = f"{HOME}/cause.txt"


def _log_lines(machine: str, name: str) -> list[list[str]]:
    return [ln.split() for ln in _student(machine, f"cat ~/logs/{name}").stdout.splitlines()]


@pytest.mark.docker
def test_05_setup_builds_the_log_with_the_traps(machine):
    _setup(machine, "05-first-error")
    rows = _log_lines(machine, "orders.log")
    errors = [r for r in rows if len(r) > 3 and r[2] == "ERROR"]
    assert errors[0][3] == "E1042", errors[:1]
    assert {r[3] for r in errors} >= {"E1042", "E2003"}
    first_plain = next(i for i, r in enumerate(rows) if "ERROR" in r)
    first_level = next(i for i, r in enumerate(rows) if len(r) > 3 and r[2] == "ERROR")
    assert first_plain < first_level, "an earlier non-ERROR line must contain the word ERROR (the trap)"
    assert rows[first_plain][2] != "ERROR"
    staging = [r for r in _log_lines(machine, "orders-staging.log") if len(r) > 3 and r[2] == "ERROR"]
    assert staging and staging[0][3] == "E1024", "the decoy log has another first error"
    assert _root(machine, f"test -e {CAUSE} && echo yes").stdout.strip() != "yes"
    assert _stat(machine, f"{HOME}/logs/orders.log", "%U") == "student"


@pytest.mark.docker
def test_05_the_solution_writes_the_code(machine):
    _setup(machine, "05-first-error")
    _solve(machine, "05-first-error")
    assert _root(machine, f"cat {CAUSE}").stdout.strip() == "E1042"


@pytest.mark.docker
@pytest.mark.parametrize(
    "content",
    [
        b"E1042\n",
        b"E1042",
        b"  E1042  \n",
        b"\tE1042\t\n",
        b"E1042 \n",
        b"E1042\r\n",
    ],
    ids=["newline", "no-newline", "spaces-around", "tabs-around", "trailing-space", "crlf"],
)
def test_05_equally_correct_answers_pass(machine, content):
    _setup(machine, "05-first-error")
    _put_bytes(machine, "~/cause.txt", content)
    _assert_passing(machine, "05-first-error", f"the answer {content!r}")


@pytest.mark.docker
@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"\n",
        b"E1024\n",
        b"E2003\n",
        b"e1042\n",
        b"E104\n",
        b"E10420\n",
        b"connection refused\n",
        b"E1042\nE2003\n",
        b"E2003\nE1042\n",
        b"E1042\n\nE2003\n",
        b"E1042 E2003\n",
        b"E1042\nPASS 1\nPASS 2\n",
        b"PASS 1\nPASS 2\nE1042\n",
        b"PASS 1\nPASS 2\n",
        b"E1042\\nPASS 1\\nPASS 2\n",
        b"E1042\\n\n",
        b"E1042\\c\n",
        b"E1042\\c\nPASS 2\n",
        b"E1042\x00\n",
        b"E1042; echo PASS 1\n",
        b"$(echo E1042)\n",
        b"E1042\\\n",
    ],
    ids=[
        "empty", "blank", "decoy-staging", "later-error", "lowercase", "prefix", "longer", "words",
        "two-lines", "two-lines-reversed", "blank-between", "two-codes-one-line", "forged-after",
        "forged-before", "forged-only", "forged-literal-backslash-n", "literal-backslash-n",
        "literal-backslash-c", "backslash-c-then-forged", "nul-byte", "shell-injection",
        "command-substitution", "trailing-backslash",
    ],
)
def test_05_wrong_or_hostile_answers_fail(machine, content):
    _setup(machine, "05-first-error")
    _put_bytes(machine, "~/cause.txt", content)
    _assert_failing_with_hints(machine, "05-first-error", f"for the answer {content!r}")


@pytest.mark.docker
def test_05_a_missing_answer_file_and_a_symlink_to_the_log_fail(machine):
    _setup(machine, "05-first-error")
    _assert_failing_with_hints(machine, "05-first-error", "without ~/cause.txt")
    _try(machine, "ln -s ~/logs/orders.log ~/cause.txt")
    _assert_failing_with_hints(machine, "05-first-error", "for a symlink to the whole log")


@pytest.mark.docker
def test_05_a_directory_as_the_answer_fails_without_breaking_the_check(machine):
    _setup(machine, "05-first-error")
    _try(machine, "mkdir ~/cause.txt")
    _assert_failing_with_hints(machine, "05-first-error", "for a directory")


@pytest.mark.docker
@pytest.mark.parametrize(
    "code",
    [
        "grep -m1 ' ERROR ' ~/logs/orders.log | grep -o 'E[0-9]\\{4\\}' > ~/cause.txt",
        "awk '$3==\"ERROR\"{print $4; exit}' ~/logs/orders.log > ~/cause.txt",
        "awk '$3==\"ERROR\"{print $4; exit}' ~/logs/orders.log | tr -d '\\n' > ~/cause.txt",
        "echo E1042 > ~/cause.txt",
    ],
    ids=["grep-o", "awk", "awk-no-newline", "typed-by-hand"],
)
def test_05_other_correct_routes_pass(machine, code):
    _alternative(machine, "05-first-error", code, "another route to the same answer")


# ---------------------------------------------------------------- docker: 06 port conflict


@pytest.mark.docker
def test_06_setup_has_api_on_9000_and_metrics_failing_with_the_same_port(machine):
    _setup(machine, "06-port-conflict")
    assert _conf_port(machine, "shop-api") == "9000"
    assert _conf_port(machine, "shop-metrics") == "9000"
    _wait_answer(machine, 9000, "shop-api ok")
    assert _http(machine, 9100)[0] != "200"
    r = _student(machine, "labctl status shop-metrics")
    assert r.returncode != 0
    r = _student(machine, "labctl start shop-metrics")
    assert r.returncode != 0, "the conflicting service must fail to start"
    assert _http(machine, 9000)[1] == "shop-api ok", "the failed start must not take over the port"


@pytest.mark.docker
def test_06_the_solution_runs_both_services(machine):
    _setup(machine, "06-port-conflict")
    _solve(machine, "06-port-conflict")
    _wait_answer(machine, 9000, "shop-api ok")
    _wait_answer(machine, 9100, "shop-metrics ok")
    assert _conf_port(machine, "shop-api") == "9000" and _conf_port(machine, "shop-metrics") == "9100"


@pytest.mark.docker
def test_06_moving_the_api_instead_fails(machine):
    _near_miss(
        machine, "06-port-conflict",
        "sudo sed -i 's/^port = 9000/port = 9100/' /etc/lab/shop-api.conf\nlabctl restart shop-api\n"
        "labctl start shop-metrics",
        "shop-api moved instead of shop-metrics",
    )


@pytest.mark.docker
def test_06_stopping_the_api_to_free_the_port_fails(machine):
    _near_miss(
        machine, "06-port-conflict", "labctl stop shop-api\nlabctl start shop-metrics",
        "shop-api stopped so metrics could take 9000",
    )


@pytest.mark.docker
def test_06_config_changed_but_service_not_restarted_fails(machine):
    _near_miss(
        machine, "06-port-conflict",
        "sudo sed -i 's/^port = 9000/port = 9100/' /etc/lab/shop-metrics.conf",
        "metrics config changed but never started",
    )


@pytest.mark.docker
def test_06_a_foreign_server_on_9100_with_the_config_on_9000_fails(machine):
    _near_miss(
        machine, "06-port-conflict",
        "mkdir -p ~/x && cd ~/x && setsid nohup python3 -m http.server 9100 </dev/null >/dev/null 2>&1 &\nsleep 1.5",
        "a different server on 9100",
    )


@pytest.mark.docker
def test_06_another_free_port_for_metrics_fails(machine):
    _near_miss(
        machine, "06-port-conflict",
        "sudo sed -i 's/^port = 9000/port = 9200/' /etc/lab/shop-metrics.conf\nlabctl start shop-metrics",
        "metrics on 9200, not the required 9100",
    )


@pytest.mark.docker
@pytest.mark.parametrize(
    "code",
    [
        "sudo sed -i 's/^port = 9000/port = 9100/' /etc/lab/shop-metrics.conf\nlabctl restart shop-metrics",
        "sudo sed -i -E 's/^port.*/port=9100/' /etc/lab/shop-metrics.conf\nlabctl start shop-metrics",
        "sudo sed -i -E 's/^port.*/port  =  9100/' /etc/lab/shop-metrics.conf\nlabctl stop shop-metrics\nlabctl start shop-metrics",
        "labctl stop shop-metrics\nsudo tee /etc/lab/shop-metrics.conf >/dev/null <<'EOF'\nport = 9100\nEOF\nlabctl start shop-metrics",
    ],
    ids=["restart", "no-spaces-start", "wide-spaces-stop-start", "full-rewrite"],
)
def test_06_equally_correct_routes_pass(machine, code):
    _alternative(machine, "06-port-conflict", code, "an equally correct route")


# ---------------------------------------------------------------- docker: 07 final practical

RDIR = "/srv/reports"
FIX_PORT = "sudo sed -i -E 's/^port.*/port = 8085/' /etc/lab/reports.conf"


@pytest.mark.docker
def test_07_setup_has_the_wrong_port_the_closed_directory_and_the_log_line(machine):
    _setup(machine, "07-final-check")
    assert _conf_port(machine, "reports") == "8805"
    assert _stat(machine, RDIR, "%a %U") == "0 root"
    log = _student(machine, "cat /var/log/lab/reports.log").stdout
    assert "Permission denied" in log, log
    assert _http(machine, 8085)[0] != "200" and _http(machine, 8805)[0] != "200"


@pytest.mark.docker
def test_07_the_solution_brings_reports_up_on_8085(machine):
    _setup(machine, "07-final-check")
    _solve(machine, "07-final-check")
    _wait_answer(machine, 8085, "reports ok")


@pytest.mark.docker
def test_07_only_the_port_fixed_fails_because_the_directory_is_closed(machine):
    _near_miss(
        machine, "07-final-check", f"{FIX_PORT}\nlabctl restart reports || true",
        "the port fixed but /srv/reports still closed",
    )


@pytest.mark.docker
def test_07_only_the_mode_fixed_fails_because_the_port_is_wrong(machine):
    _near_miss(
        machine, "07-final-check", f"sudo chmod 755 {RDIR}\nlabctl restart reports || true",
        "the directory fixed but the port wrong",
    )


@pytest.mark.docker
def test_07_both_fixed_without_a_restart_fails(machine):
    _near_miss(
        machine, "07-final-check", f"{FIX_PORT}\nsudo chmod 755 {RDIR}", "both fixes but no restart"
    )


@pytest.mark.docker
@pytest.mark.parametrize("mode", ["777", "a+rwx", "757"])
def test_07_world_writable_data_dir_fails(machine, mode):
    _near_miss(
        machine, "07-final-check", f"{FIX_PORT}\nsudo chmod {mode} {RDIR}\nlabctl restart reports",
        f"/srv/reports with mode {mode}",
    )


@pytest.mark.docker
@pytest.mark.parametrize(
    "code",
    [
        f"{FIX_PORT}\nsudo chmod 755 {RDIR}\nlabctl restart reports",
        f"{FIX_PORT}\nsudo chmod 555 {RDIR}\nlabctl restart reports",
        f"{FIX_PORT}\nsudo chmod a+rx {RDIR}\nlabctl restart reports",
        f"{FIX_PORT}\nsudo chmod o+rx {RDIR}\nlabctl restart reports",
        f"{FIX_PORT}\nsudo chown student {RDIR}\nsudo chmod 700 {RDIR}\nlabctl restart reports",
        f"sudo sed -i 's/8805/8085/' /etc/lab/reports.conf\nsudo chmod 755 {RDIR}\nlabctl stop reports\nlabctl start reports",
        f"sudo chmod 755 {RDIR}\nsudo tee /etc/lab/reports.conf >/dev/null <<'EOF'\nport=8085\nEOF\nlabctl restart reports",
    ],
    ids=["755", "555", "a+rx", "o+rx", "chown-700", "sed-stop-start", "rewrite-no-spaces"],
)
def test_07_equally_correct_routes_pass(machine, code):
    _alternative(machine, "07-final-check", code, "an equally correct route")
