"""Acceptance tests for issue #839: the java smoke lab and the deploy smoke check.

Spec docs/superpowers/specs/2026-12-07-java-course-design.md P4-P5, plan
docs/superpowers/plans/2026-12-07-java-course.md task 8, decisions D251 (the course check),
D54/D36/D128 (how the smoke works), D250 amendment 1 (image build caps).

Contract fixed by this exam (the plan leaves these details open; the implementer follows them)
-------------------------------------------------------------------------------------------
1. Content: `labs/content/smoke/java-smoke/` (the lab id and its folder are both `java-smoke`).
   lab.yaml: `course: java`, `status: internal`, `image: java`, internet false, sudo false, en and
   he title and description. `theory.en.md` and `theory.he.md` next to it. Exactly one task, a
   hands-on one, with task, hint and solution texts in en and he, plus `setup.sh`, `check.sh` and
   `solution.sh` (LF endings, shebang, executable in git). `check.sh` calls `lf-javacheck` as the
   `student` (`su student -s /bin/sh -c ...`, the README of the checker). `setup.sh` leaves the
   task untouched (the student's file is absent), `solution.sh` run as student solves the task.
   Untouched, `check.sh` prints `FAIL 1 <hint>` where the hint says the file is missing (the word
   `missing`) in plain words, no javac or stack wording; solved, every item is `PASS`.
   A `pom.xml` in the lab (optional) pins maven-compiler-plugin 3.11.0, maven-surefire-plugin
   3.2.5 and maven-jar-plugin 3.3.0 (the versions seeded in the image's read-only /opt/m2).
2. Course check (D251): the smoke student (cohort exactly `lf-smoke`, a multi-engineering class)
   starts `java-smoke`; every other student gets 404 `{"detail": "unknown_lab"}`, byte for byte
   what a missing lab answers (D54), also a student of a java class, also look-alike cohort names.
   A multi-engineering student (the smoke one included) still gets that 404 for a PUBLISHED java
   lab: only an `internal` lab skips the course check.
3. Deploy smoke: a new client `labs/deploy/smoke/java_smoke.py`, same shape as `tasks.py`
   (`python java_smoke.py [BASE_URL]`, env SMOKE_ID, SMOKE_PASSWORD, SMOKE_TIMEOUT; exit 2 naming a
   missing variable; failure is exit 1 and a last stderr line `smoke failed: <step>: <reason>`;
   never prints the password, cookie, id or a traceback). One session of `java-smoke`, stdout
   lines `ok <step>` in this order: `start <sid>` (a session id), `terminal` (the shell prompt),
   `show`, `check-fail` (passed false, first checklist item failed with a hint that contains
   `missing`, no key outside passed/attempts/reason/checklist), `fix` (a command typed in the
   terminal: the solution), `check-pass` (passed true), `end`. The session is ended whenever it
   was started. `server-smoke.yml`, in the `client` step (check=terminal only): after tasks.py,
   before the soak, once (no loop: spec P5 says one Java session on the server), under
   `timeout -k 10 <n>`, only when the earlier clients passed, the credentials in the environment
   and not in argv; the session id goes to the step output `java_sid`; the "container is gone"
   step takes it as `JAVA_SESSION_ID` and polls it like the other two (that is how memory comes
   back: the container is removed).
Docker cases run `check.sh` of the lab in the real java image built from labs/images/java.
The live smoke after deploy is the manager's check, not part of this exam.

DB cases need a throwaway Postgres in LF_TEST_DATABASE_URL (skipped locally, CI sets it); docker
cases are marked `docker`. Student ids and passwords are synthetic.
"""

import asyncio
import datetime as dt
import hashlib
import hmac
import itertools
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import threading
import time
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest
import yaml

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
CONTENT_ROOT = REPO_ROOT / "labs" / "content"
LAB_DIR = CONTENT_ROOT / "smoke" / "java-smoke"
SMOKE_DIR = REPO_ROOT / "labs" / "deploy" / "smoke"
CLIENT = SMOKE_DIR / "java_smoke.py"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "server-smoke.yml"
JAVA_DIR = REPO_ROOT / "labs" / "images" / "java"
OWNER_SQL = REPO_ROOT / "labs" / "deploy" / "db" / "001-create-schema-and-role.sql"
LAB_ID = "java-smoke"
EXAM_TAG = "lf-lab-java:exam"
BUILD_CAPS = (540, 300)  # attempt 1; one retry only after a timeout (D250 amendment 1)
PINS = {
    "maven-compiler-plugin": "3.11.0",
    "maven-surefire-plugin": "3.2.5",
    "maven-jar-plugin": "3.3.0",
}
HEBREW = re.compile("[֐-׿]")
SCHEMA = "learning_factory"
APP_ROLE = "lf_app"
APP_PASSWORD = "test-only-" + "pw"  # throwaway
TEST_SECRET = "test-only-id-" + "secret"  # throwaway
COHORT_PASSWORD = "class-" + "password-1"  # throwaway
SMOKE_ID = "990000000000000000000000000001"
SMOKE_PASSWORD = "smoke-java-" + "pw-0001"  # throwaway
TODAY = dt.datetime.now(dt.UTC).date()
DAY = dt.timedelta(days=1)
_n = itertools.count(1)


def text(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(REPO_ROOT)} is missing"
    return path.read_bytes().decode("utf-8")


def lab_data() -> dict:
    return yaml.safe_load(text(LAB_DIR / "lab.yaml"))


def task_id() -> str:
    tasks = lab_data()["tasks"]
    assert len(tasks) == 1, tasks
    return str(tasks[0]["id"])


def task_dir() -> Path:
    return LAB_DIR / "tasks" / task_id()


# ================================================================ criterion 1: the lab content


def test_the_java_smoke_lab_has_the_course_status_and_image_the_plan_names():
    # catches: a lab left in the default course (the course check would then never be needed), a
    # published lab (students would see it in the catalog), a term image (no JDK, no lf-javacheck)
    data = lab_data()
    assert data["id"] == LAB_ID
    assert data["course"] == "java"
    assert data["status"] == "internal"
    assert data["image"] == "java"
    assert data.get("internet", False) is False
    assert data.get("sudo", False) is False


def test_the_lab_has_en_and_he_title_and_description():
    # catches: a lab with one language only (every lab needs both, the loader refuses it)
    data = lab_data()
    for key in ("title", "description"):
        for lang in ("en", "he"):
            assert str(data[key][lang]).strip(), f"{key}.{lang}"


def test_the_lab_has_exactly_one_hands_on_task():
    # catches: a quiz as the only task (nothing for lf-javacheck to check) or a second task that
    # the smoke client does not drive
    tasks = lab_data()["tasks"]
    assert [t["kind"] for t in tasks] == ["hands-on"]
    assert tasks[0]["checklist"], "a hands-on task needs a checklist"


def test_the_content_loader_loads_the_java_smoke_lab_without_errors():
    # catches: a lab the real loader refuses (missing theory or hint for a java lab, a bad lesson
    # for the java course, scripts that are not executable), which a file-shape test cannot see
    from app.content import load_labs

    result = load_labs(CONTENT_ROOT)
    errors = {k: v for k, v in result.errors.items() if "java-smoke" in k}
    assert not errors, errors
    assert LAB_ID in result.labs, sorted(result.labs)
    lab = result.labs[LAB_ID]
    assert (lab.course, lab.status, lab.image) == ("java", "internal", "java")
    assert lab.has_theory
    assert [(t.id, t.kind, t.has_hint) for t in lab.tasks] == [(task_id(), "hands-on", True)]


def test_theory_hint_task_and_solution_texts_exist_in_en_and_he():
    # catches: a missing Hebrew text, a Hebrew file that is a copy of the English one
    for stem in ("theory",):
        for lang in ("en", "he"):
            assert text(LAB_DIR / f"{stem}.{lang}.md").strip(), f"{stem}.{lang}.md is empty"
    for stem in ("task", "hint", "solution"):
        for lang in ("en", "he"):
            assert text(task_dir() / f"{stem}.{lang}.md").strip(), f"{stem}.{lang}.md is empty"
    for path in (LAB_DIR / "theory.he.md", *(task_dir() / f"{s}.he.md" for s in ("task", "hint"))):
        assert HEBREW.search(text(path)), f"{path.name} has no Hebrew text"


def test_scripts_are_lf_shell_scripts_executable_in_git():
    # catches: CRLF endings (a Windows checkout breaks `sh`), a script committed as 100644
    for name in ("setup.sh", "check.sh", "solution.sh"):
        path = task_dir() / name
        body = text(path)
        assert "\r" not in body, f"{name} has CRLF endings"
        assert re.match(r"#!(/bin/(ba)?sh|/usr/bin/env (ba)?sh)\n", body), f"{name}: shebang"
        rel = str(path.relative_to(REPO_ROOT))
        tracked = subprocess.run(
            ["git", "ls-files", "-s", rel], capture_output=True, text=True, cwd=REPO_ROOT
        ).stdout.split()
        if tracked:
            assert tracked[0] == "100755", f"{name} is mode {tracked[0]} in git"
        elif sys.platform != "win32":
            assert path.stat().st_mode & stat.S_IXUSR, f"{name} is not executable"


def test_check_sh_uses_lf_javacheck_as_the_student_and_is_deterministic():
    # catches: a check that greps the source instead of compiling and running it, a check that
    # runs javac as root, a check that waits on the network or the clock
    body = text(task_dir() / "check.sh")
    assert "lf-javacheck" in body
    assert re.search(r"\bsu\s+(-\s+)?student\b", body), "lf-javacheck must run as the student"
    assert "PASS" in body and "FAIL" in body
    for noisy in ("curl", "wget", "ping ", "RANDOM", "$(date", "`date", "/dev/urandom", "nc "):
        assert noisy not in body, f"check.sh must be deterministic, found {noisy!r}"


def test_solution_sh_and_setup_sh_do_not_use_the_network():
    # catches: a solution that downloads its answer (labs have no network, so the smoke would fail
    # only after deploy)
    for name in ("setup.sh", "solution.sh"):
        body = text(task_dir() / name)
        for noisy in ("curl", "wget", "git clone", "apt", "pip "):
            assert noisy not in body, f"{name}: {noisy!r}"


def _pom_problems(xml: str) -> list[str]:
    """Every maven plugin the seed holds is declared with its exact seeded version."""
    root = ET.fromstring(xml)
    found: dict[str, list[str]] = {}
    for plugin in root.iter():
        if plugin.tag.rsplit("}", 1)[-1] != "plugin":
            continue
        fields = {c.tag.rsplit("}", 1)[-1]: (c.text or "").strip() for c in plugin}
        found.setdefault(fields.get("artifactId", ""), []).append(fields.get("version", ""))
    problems = []
    for artifact, version in PINS.items():
        if artifact not in found:
            problems.append(f"{artifact} is not declared (the offline default is not seeded)")
        elif any(v != version for v in found[artifact]):
            problems.append(f"{artifact} must be pinned to {version}, got {found[artifact]}")
    return problems


def test_any_pom_in_the_lab_pins_the_seeded_plugin_versions():
    # catches: a bare pom (Maven 3.8.7 defaults such as compiler 3.1 are not in /opt/m2, so the
    # build fails offline), a plugin on another version than the seed
    poms = sorted(LAB_DIR.rglob("pom.xml")) if LAB_DIR.is_dir() else []
    for pom in poms:
        problems = _pom_problems(text(pom))
        assert not problems, f"{pom.relative_to(REPO_ROOT)}: {problems}"


def test_the_pom_check_itself_refuses_a_bare_pom_and_a_wrong_version():
    # catches: a pom check that passes everything (the previous case would then prove nothing)
    good = "<project><build><plugins>" + "".join(
        f"<plugin><artifactId>{a}</artifactId><version>{v}</version></plugin>"
        for a, v in PINS.items()
    ) + "</plugins></build></project>"
    assert _pom_problems(good) == []
    assert len(_pom_problems("<project><build/></project>")) == 3
    wrong = good.replace("3.11.0", "3.1")
    assert any("maven-compiler-plugin" in p for p in _pom_problems(wrong))
    unversioned = good.replace("<version>3.2.5</version>", "")
    assert any("maven-surefire-plugin" in p for p in _pom_problems(unversioned))


# ===================== criterion 2: the course check (D251)


def _admin_dsn() -> str:
    dsn = os.environ.get("LF_TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("LF_TEST_DATABASE_URL not set (no Postgres available)")
    host = urlsplit(dsn).hostname
    if host not in ("localhost", "127.0.0.1", "::1"):
        pytest.fail(f"LF_TEST_DATABASE_URL must point at a local throwaway Postgres, not {host!r}")
    return dsn


def _app_dsn(admin_dsn: str) -> str:
    parts = urlsplit(admin_dsn)
    host = parts.hostname or "localhost"
    if ":" in host:
        host = f"[{host}]"
    netloc = f"{APP_ROLE}:{APP_PASSWORD}@{host}"
    if parts.port:
        netloc += f":{parts.port}"
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def _run_as(dsn: str, fn):
    async def go():
        import asyncpg  # a missing asyncpg must fail, not skip

        conn = await asyncpg.connect(dsn, statement_cache_size=0)
        try:
            return await fn(conn)
        finally:
            await conn.close()

    return asyncio.run(go())


def id_hash(raw: str) -> str:
    return hmac.new(TEST_SECRET.encode(), raw.lstrip("0").encode(), hashlib.sha256).hexdigest()


def fresh_ip() -> str:
    n = next(_n)
    return f"10.83.{n // 250}.{n % 250 + 1}"


class FakeRuntime:
    def __init__(self) -> None:
        self.started: list = []

    async def start(self, spec):
        self.started.append(spec)
        return str(spec["name"])

    async def remove(self, name):
        return None

    async def list_lab_containers(self):
        return []

    async def exec_script(self, name, script, timeout=None):
        from app.runtime import ExecResult

        return ExecResult(0, "", False)


PUBLISHED_JAVA = "java-pub-839"


def _write_published_java_lab(root: Path) -> None:
    """A valid PUBLISHED java-course lab (the real java labs come later), synthetic content."""
    d = root / "java" / PUBLISHED_JAVA
    task = d / "tasks" / "01-one"
    task.mkdir(parents=True)
    (d / "lab.yaml").write_text(
        f"id: {PUBLISHED_JAVA}\ncourse: java\nmodule: 1\nlesson: 1\n"
        "title:\n  en: Published java\n  he: Published java\n"
        "description:\n  en: Test lab.\n  he: Test lab.\n"
        "image: java\ntime_limit_min: 15\ninternet: false\nallow_domains: []\nsudo: false\n"
        "status: published\n"
        "tasks:\n  - id: 01-one\n    kind: hands-on\n    checklist:\n      - en: Do it\n"
        "        he: Do it\n",
        encoding="utf-8",
    )
    for name in ("theory.en.md", "theory.he.md"):
        (d / name).write_text("Theory.\n", encoding="utf-8")
    for stem in ("task", "hint", "solution"):
        for lang in ("en", "he"):
            (task / f"{stem}.{lang}.md").write_text("Text.\n", encoding="utf-8")
    for name, body in (("setup.sh", "exit 0"), ("check.sh", "echo 'PASS 1'")):
        (task / name).write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        (task / name).chmod(0o755)


@pytest.fixture(scope="module")
def _db():
    admin_dsn = _admin_dsn()

    async def reset(conn):
        await conn.execute(f"drop schema if exists {SCHEMA} cascade")
        assert OWNER_SQL.is_file(), f"{OWNER_SQL} is missing"
        await conn.execute(OWNER_SQL.read_text(encoding="utf-8"))
        await conn.execute(f"alter role {APP_ROLE} password '{APP_PASSWORD}'")

    _run_as(admin_dsn, reset)
    return admin_dsn


class Env:
    def __init__(self, admin_dsn, client, runtime):
        self.admin_dsn, self.client, self.app, self.runtime = admin_dsn, client, client.app, runtime
        self.cohorts: dict[tuple[str, str], int] = {}

    def sql(self, fn):
        return _run_as(self.admin_dsn, fn)

    def student_in(self, cohort_name: str, course: str = "multi-engineering"):
        """Seed a fake student in cohort `cohort_name` of `course`; log in, return the client."""
        from argon2 import PasswordHasher
        from fastapi.testclient import TestClient

        raw = str(839000000 + next(_n))
        pw = PasswordHasher().hash(COHORT_PASSWORD)
        key = (cohort_name, course)

        async def seed(conn):
            if key not in self.cohorts:
                self.cohorts[key] = await conn.fetchval(
                    f"insert into {SCHEMA}.cohorts (name, password_hash, access_until, course) "
                    "values ($1, $2, $3, $4) returning id",
                    cohort_name, pw, TODAY + 30 * DAY, course,
                )
            await conn.execute(
                f"insert into {SCHEMA}.students (id_hash, name, cohort_id, access_until) "
                "values ($1, $2, $3, $4)",
                id_hash(raw), f"Fake Student {raw}", self.cohorts[key], None,
            )

        self.sql(seed)
        c = TestClient(self.app, base_url="https://testserver", client=(fresh_ip(), 50000))
        c.portal = self.client.portal
        resp = c.post("/api/auth/login", json={"id": raw, "password": COHORT_PASSWORD})
        assert resp.status_code == 200, resp.text
        return c


@pytest.fixture
def env(_db, monkeypatch, tmp_path, no_janitor):
    from fastapi.testclient import TestClient

    content = tmp_path / "content"
    shutil.copytree(CONTENT_ROOT, content)
    _write_published_java_lab(content)
    meminfo = tmp_path / "meminfo"
    meminfo.write_text(
        "MemTotal: 32768000 kB\nMemFree: 8192000 kB\nMemAvailable: 16384000 kB\nSwapTotal: 0 kB\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("LF_DATABASE_URL", _app_dsn(_db))
    monkeypatch.setenv("LF_ID_SECRET", TEST_SECRET)
    monkeypatch.setenv("LF_CONTENT_DIR", str(content))
    monkeypatch.setenv("LF_MEMINFO_PATH", str(meminfo))
    monkeypatch.setenv("LF_DOCKER_HOST", f"unix://{tmp_path / 'no-docker.sock'}")
    monkeypatch.setenv("LF_DISK_RESERVE_GB", "0")
    monkeypatch.setenv("LF_JANITOR_INTERVAL_S", "3600")
    monkeypatch.setenv("LF_MAX_TERM", "1000")
    monkeypatch.setenv("LF_MAX_JAVA", "1000")
    for var in (
        "LF_TRUSTED_PROXY", "LF_MAX_CODE", "LF_MEM_RESERVE_MB", "LF_HEARTBEAT_TIMEOUT_S",
        "LF_DISK_PATH", "LF_SETUP_TIMEOUT_S", "LF_CHECK_TIMEOUT_S",
    ):
        monkeypatch.delenv(var, raising=False)
    from app.main import app

    async def end_all(conn):
        await conn.execute(
            f"update {SCHEMA}.lab_sessions set status = 'ended', ended_at = now(), "
            "end_reason = 'orphan' where status in ('starting', 'running')"
        )

    runtime = FakeRuntime()
    with TestClient(app, base_url="https://testserver", client=(fresh_ip(), 50000)) as c:
        app.state.runtime = runtime
        e = Env(_db, c, runtime)
        e.sql(end_all)
        yield e
        e.sql(end_all)


def _need_labs(env: Env, smoke: bool = True) -> None:
    labs = env.app.state.labs
    if smoke:
        assert LAB_ID in labs, f"the manager did not load {LAB_ID}: {sorted(labs)}"
    assert PUBLISHED_JAVA in labs, "the synthetic published java lab did not load"


def test_the_smoke_student_can_start_java_smoke(env):
    # catches: the course check still refusing an internal java lab for the multi-engineering smoke
    # class (the 404 the #832 review found), a lab that cannot start at all
    _need_labs(env)
    client = env.student_in("lf-smoke")
    resp = client.post("/api/sessions", json={"lab_id": LAB_ID})
    assert resp.status_code in (200, 201), resp.text
    assert resp.json()["lab_id"] == LAB_ID
    assert len(env.runtime.started) == 1


def test_the_smoke_student_still_starts_smoke_tasks(env):
    # catches: an exemption that replaces the course check by something that breaks the old lab
    client = env.student_in("lf-smoke")
    resp = client.post("/api/sessions", json={"lab_id": "smoke-tasks"})
    assert resp.status_code in (200, 201), resp.text
    assert resp.json()["lab_id"] == "smoke-tasks"


def test_a_student_of_a_java_class_gets_unknown_lab_for_java_smoke(env):
    # catches: an exemption keyed on the lab's course instead of the cohort (every java student
    # could then start the internal lab), the refusal text changed
    _need_labs(env)
    client = env.student_in("Fake java class", course="java")
    resp = client.post("/api/sessions", json={"lab_id": LAB_ID})
    assert resp.status_code == 404, resp.text
    assert resp.json() == {"detail": "unknown_lab"}
    assert env.runtime.started == []


def test_a_multi_engineering_student_gets_unknown_lab_for_java_smoke(env):
    # catches: an exemption for every student (internal check dropped with the course check)
    _need_labs(env)
    client = env.student_in("Fake class")
    resp = client.post("/api/sessions", json={"lab_id": LAB_ID})
    assert resp.status_code == 404, resp.text
    assert resp.json() == {"detail": "unknown_lab"}
    assert env.runtime.started == []


def test_the_java_smoke_refusal_is_byte_identical_to_a_missing_lab_for_both_courses(env):
    # catches: a refusal body or status that tells a student the internal lab exists (D54)
    _need_labs(env)
    for name, course in (("Fake class", "multi-engineering"), ("Fake java class", "java")):
        client = env.student_in(name, course=course)
        missing = client.post("/api/sessions", json={"lab_id": "no-such-lab-839"})
        internal = client.post("/api/sessions", json={"lab_id": LAB_ID})
        assert (internal.status_code, internal.content) == (missing.status_code, missing.content)


@pytest.mark.parametrize("name", ["lf-smoke-2", "LF-SMOKE", "lf-smoke ", "lf-smoke-java"])
def test_a_look_alike_cohort_of_either_course_cannot_start_java_smoke(env, name):
    # catches: the exemption using the loose `is_smoke_cohort` match instead of the exact
    # `is_smoke_member` one (#128), or a second reserved cohort for java
    _need_labs(env)
    for course in ("multi-engineering", "java"):
        client = env.student_in(name, course=course)
        resp = client.post("/api/sessions", json={"lab_id": LAB_ID})
        assert resp.status_code == 404, f"{name!r} ({course}): {resp.text}"
        assert resp.json() == {"detail": "unknown_lab"}


def test_a_multi_engineering_student_still_gets_unknown_lab_for_a_published_java_lab(env):
    # catches: a course check removed for every lab (D251 skips it for internal labs only)
    _need_labs(env, smoke=False)
    client = env.student_in("Fake class")
    resp = client.post("/api/sessions", json={"lab_id": PUBLISHED_JAVA})
    missing = client.post("/api/sessions", json={"lab_id": "no-such-lab-839"})
    assert resp.status_code == 404, resp.text
    assert resp.json() == {"detail": "unknown_lab"}
    assert (resp.status_code, resp.content) == (missing.status_code, missing.content)
    assert env.runtime.started == []


def test_the_smoke_student_still_gets_unknown_lab_for_a_published_java_lab(env):
    # catches: an exemption that follows the smoke cohort for every lab instead of the internal
    # ones (the smoke student would then reach every published java lab)
    _need_labs(env, smoke=False)
    client = env.student_in("lf-smoke")
    resp = client.post("/api/sessions", json={"lab_id": PUBLISHED_JAVA})
    assert resp.status_code == 404, resp.text
    assert resp.json() == {"detail": "unknown_lab"}
    assert env.runtime.started == []


def test_a_java_student_still_starts_a_published_java_lab(env):
    # catches: a course check broken the other way round (java students refused their own labs)
    _need_labs(env, smoke=False)
    client = env.student_in("Fake java class", course="java")
    resp = client.post("/api/sessions", json={"lab_id": PUBLISHED_JAVA})
    assert resp.status_code in (200, 201), resp.text
    assert resp.json()["lab_id"] == PUBLISHED_JAVA


# ================================================================ criterion 3a: the workflow wiring


def _workflow() -> dict:
    return yaml.safe_load(text(WORKFLOW))


def _steps() -> list[dict]:
    return list(_workflow()["jobs"]["smoke"]["steps"])


def _step(step_id: str | None = None, name: str | None = None) -> dict:
    for s in _steps():
        if (step_id and s.get("id") == step_id) or (name and name in s.get("name", "")):
            return s
    raise AssertionError(f"no step {step_id or name!r} in server-smoke.yml")


def _client_run() -> str:
    return _step(step_id="client")["run"]


def test_the_client_step_runs_the_java_smoke_client_once_and_only_for_check_terminal():
    # catches: no java step at all, a java smoke that also runs for check=isolation, a loop of java
    # sessions (the spec allows one Java session on the server)
    step = _step(step_id="client")
    assert "terminal" in str(step.get("if", "")), "the client step is the terminal path only"
    run = step["run"]
    assert run.count("labs/deploy/smoke/java_smoke.py") == 1, "exactly one java smoke invocation"
    line = next(ln for ln in run.splitlines() if "java_smoke.py" in ln)
    assert re.search(r"timeout -k 10 \d+ python labs/deploy/smoke/java_smoke\.py", line), line
    lines = run.splitlines()
    at = next(i for i, ln in enumerate(lines) if "java_smoke.py" in ln)
    since = next(i for i, ln in enumerate(lines) if "tasks.py" in ln and "timeout" in ln)
    for ln in lines[since:at]:
        assert not re.match(r"\s*(for|while|until)\b", ln), f"the java smoke sits in a loop: {ln}"


def test_the_java_smoke_runs_after_tasks_py_and_before_the_soak_and_only_when_they_passed():
    # catches: java smoke before the established clients (a java failure would hide their result),
    # after the soak (30 sessions with a broken java check), or run after an earlier client failed
    run = _client_run()
    assert run.index("terminal.py") < run.index("tasks.py") < run.index("java_smoke.py")
    assert run.index("java_smoke.py") < run.index("soak.py")
    between = run[run.index("tasks.py") : run.index("java_smoke.py")]
    assert re.search(r'if \[ "\$st" = 0 \]', between), "the java smoke needs `st` to be 0 first"
    assert "set -e" in run and "set +e" in run


def test_the_java_smoke_gets_its_credentials_from_the_environment_not_argv():
    # catches: the per-run password on a command line (visible in the process list)
    run = _client_run()
    line = next(ln for ln in run.splitlines() if "java_smoke.py" in ln)
    after = line.split("java_smoke.py", 1)[1]
    assert "SMOKE_PASSWORD" not in after and "SMOKE_ID" not in after
    assert run.index("export SMOKE_ID SMOKE_PASSWORD") < run.index("java_smoke.py")


def test_the_java_smoke_output_is_streamed_and_its_exit_code_is_the_step_result():
    # catches: output lost on a hang (no tee), the exit code of `tee` instead of the client's
    run = _client_run()
    line = next(ln for ln in run.splitlines() if "java_smoke.py" in ln)
    assert "tee" in line
    after = run.split("java_smoke.py", 1)[1].splitlines()
    assert any("PIPESTATUS" in ln for ln in after[:4]), "st must come from the client, not tee"


def test_the_java_session_id_is_recorded_as_the_step_output_java_sid():
    # catches: a java session whose id is never recorded (its container could never be checked)
    run = _client_run()
    assert re.search(r'echo "java_sid=\$\w+" >> "\$GITHUB_OUTPUT"', run), run
    tail = run.split("java_smoke.py", 1)[1]
    assert "ok start" in tail, "the sid is read from the `ok start` line"


def test_the_gone_check_polls_the_java_session_container_too():
    # catches: java sid recorded but never checked (memory is only known to come back when the
    # container is gone), a gone step that is skipped when only the java session started
    step = _step(name="lab container is gone")
    assert "steps.client.outputs.java_sid" in str(step.get("if", "")), step.get("if")
    assert step["env"].get("JAVA_SESSION_ID") == "${{ steps.client.outputs.java_sid }}"
    run = step["run"]
    assert "$JAVA_SESSION_ID" in run
    assert "SESSION_ID" in run and "$TASKS_SESSION_ID" in run, "the older two stay checked"
    assert "docker ps -aq --filter name=lab-$sid" in run
    assert "always()" in str(step.get("if", "")), "the gone check runs after a failed smoke too"


def test_the_isolation_check_and_the_smoke_student_steps_are_unchanged_by_the_java_smoke():
    # catches: java wiring that leaks into the isolation path or the student enable/disable
    run = _client_run()
    assert "app.cli smoke-student" in run
    assert "java_smoke.py" not in _step(name="Run the smoke on the server")["run"]
    disable = _step(name="Disable the smoke student")
    assert "java_smoke.py" not in disable["run"] and "--disable" in disable["run"]


# ===================== criterion 3b: the client, against a fake


class Fake:
    def __init__(self) -> None:
        self.mode = "good"
        self.events: list[tuple] = []
        self.sid = str(uuid.uuid4())
        self.token = "tok-" + uuid.uuid4().hex
        self.made = False
        self.shown: set[str] = set()
        self.tid = "01-task"
        self.prompt_delay = 0.3

    def reset(self, mode: str) -> None:
        self.__init__()  # type: ignore[misc]
        self.mode = mode
        self.tid = task_id()

    def names(self) -> list[str]:
        return [e[0] for e in self.events]


HINT = "The file Main.java is missing"


def _build_app(fake: Fake):
    from fastapi import FastAPI, Request, Response, WebSocket
    from fastapi.responses import JSONResponse
    from starlette.websockets import WebSocketDisconnect

    app = FastAPI()

    def has_cookie(headers) -> bool:
        return f"lf_session={fake.token}" in (headers.get("cookie") or "")

    def err(code: int, detail):
        return JSONResponse({"detail": detail}, status_code=code)

    @app.post("/api/auth/login")
    async def login(request: Request):
        body = await request.json()
        fake.events.append(("login", body.get("id"), body.get("password") == SMOKE_PASSWORD))
        if body.get("id") != SMOKE_ID or body.get("password") != SMOKE_PASSWORD:
            return err(401, "invalid_credentials")
        resp = JSONResponse({"kind": "student", "name": "Smoke Test"})
        resp.set_cookie("lf_session", fake.token, httponly=True, secure=True, samesite="lax")
        return resp

    @app.post("/api/sessions")
    async def create(request: Request):
        body = await request.json()
        fake.events.append(("create", body.get("lab_id"), has_cookie(request.headers)))
        if not has_cookie(request.headers):
            return err(401, "unauthorized")
        if fake.mode == "create_404" or body.get("lab_id") != LAB_ID:
            return err(404, "unknown_lab")
        made = {"id": fake.sid, "lab_id": LAB_ID, "status": "running"}
        return JSONResponse(made, status_code=201)

    @app.post("/api/sessions/{sid}/end")
    async def end(sid: str, request: Request):
        fake.events.append(("end", sid, has_cookie(request.headers)))
        if not has_cookie(request.headers):
            return err(401, "unauthorized")
        return Response(status_code=204)

    def guard(sid: str, tid: str, request: Request):
        if not has_cookie(request.headers):
            return err(401, "unauthorized")
        if sid != fake.sid:
            return err(404, "no_session")
        if tid != fake.tid:
            return err(404, "unknown_task")
        return None

    @app.post("/api/sessions/{sid}/tasks/{tid}/show")
    async def show(sid: str, tid: str, request: Request):
        fake.events.append(("show", tid))
        bad = guard(sid, tid, request)
        if bad:
            return bad
        fake.shown.add(tid)
        return JSONResponse({
            "id": tid, "index": 1, "total": 1, "kind": "hands-on",
            "title": {"en": "Write Main", "he": "Write Main"}, "state": "shown",
            "text": {"en": "Write Main.java", "he": "Write Main.java"},
            "checklist": [{"en": "Main.java exists", "he": "Main.java exists"}],
            "solution_available": False,
        })

    @app.post("/api/sessions/{sid}/tasks/{tid}/check")
    async def check(sid: str, tid: str, request: Request):
        fake.events.append(("check", tid, fake.made))
        bad = guard(sid, tid, request)
        if bad:
            return bad
        if tid not in fake.shown:
            return err(409, "task_not_shown")
        passed = fake.made or fake.mode == "passes_early"
        hint = {"wrong_hint": "Something else is wrong", "no_hint": None}.get(fake.mode, HINT)
        items = [
            {"n": 1, "text": {"en": "Main.java exists", "he": "x"}, "passed": passed,
             "hint": None if passed else hint},
            {"n": 2, "text": {"en": "It prints 4", "he": "x"}, "passed": passed, "hint": None},
        ]
        body = {
            "passed": passed, "attempts": sum(1 for e in fake.events if e[0] == "check"),
            "reason": None, "checklist": items,
        }
        if fake.mode == "leak_in_check":
            body["solution"] = "System.out.println(4);"
        return JSONResponse(body)

    @app.websocket("/s/{sid}/term/ws")
    async def term(ws: WebSocket, sid: str):
        offered = ws.headers.get("sec-websocket-protocol", "")
        fake.events.append(("ws", sid, has_cookie(ws.headers), "tty" in offered))
        if fake.mode == "ws_refused" or sid != fake.sid or not has_cookie(ws.headers):
            await ws.close(code=1008)
            return
        await ws.accept(subprotocol="tty")
        try:
            first = await ws.receive()
            raw = first.get("bytes") or (first.get("text") or "").encode()
            try:
                assert "AuthToken" in json.loads(raw)
            except Exception:  # noqa: BLE001
                await ws.close(code=1002)
                return
            await ws.send_bytes(b"1" + b"student@lab: /bin/bash")
            deadline = time.monotonic() + fake.prompt_delay
            while time.monotonic() < deadline:  # input before the prompt is dropped (D33)
                try:
                    msg = await asyncio.wait_for(ws.receive(), deadline - time.monotonic())
                except TimeoutError:
                    break
                if msg["type"] == "websocket.disconnect":
                    return
            await ws.send_bytes(b"0\x1b[?2004hstudent@lab:~$ ")
            while True:
                msg = await ws.receive()
                if msg["type"] == "websocket.disconnect":
                    return
                data = msg.get("bytes") or (msg.get("text") or "").encode()
                if data[:1] != b"0":
                    continue
                line = data[1:].decode("utf-8", "replace")
                if not line.rstrip("\x00").endswith(("\r", "\n")):
                    continue
                fake.events.append(("input", line.strip()))
                if line.strip() and fake.mode != "typing_ignored":
                    fake.made = True
                await ws.send_bytes(b"0" + line.strip().encode() + b"\r\n")
                await ws.send_bytes(b"0\x1b[?2004hstudent@lab:~$ ")
        except WebSocketDisconnect:
            return

    return app


@pytest.fixture(scope="module")
def fake_server():
    import uvicorn

    fake = Fake()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    config = uvicorn.Config(
        _build_app(fake), host="127.0.0.1", port=port, log_level="error", ws="auto"
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 20
    while not server.started:
        assert time.time() < deadline, "the fake manager did not start"
        time.sleep(0.05)
    yield fake, f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=10)


def run_client(base: str | None, *, sid_env: str | None = SMOKE_ID,
               password: str | None = SMOKE_PASSWORD) -> subprocess.CompletedProcess:
    assert CLIENT.is_file(), "labs/deploy/smoke/java_smoke.py is missing"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("SMOKE_", "LF_"))}
    env["SMOKE_TIMEOUT"] = "8"
    if sid_env is not None:
        env["SMOKE_ID"] = sid_env
    if password is not None:
        env["SMOKE_PASSWORD"] = password
    args = [sys.executable, str(CLIENT)] + ([base] if base else [])
    return subprocess.run(args, capture_output=True, text=True, env=env, timeout=120, cwd=REPO_ROOT)


def assert_clean(res: subprocess.CompletedProcess, fake: Fake | None = None) -> None:
    out = res.stdout + res.stderr
    assert SMOKE_PASSWORD not in out, "the password was printed"
    assert SMOKE_ID not in out, "the student id was printed"
    if fake is not None:
        assert fake.token not in out, "the session cookie was printed"
    assert "Traceback" not in out, out


STEP_LINE = re.compile(r"ok ([a-z][a-z-]*)( .*)?")


def step_names(res: subprocess.CompletedProcess) -> list[str]:
    names = []
    for line in res.stdout.splitlines():
        if line.strip():
            m = STEP_LINE.fullmatch(line.strip())
            assert m, f"not a step line: {line!r}"
            names.append(m.group(1))
    return names


def reason_line(res: subprocess.CompletedProcess) -> str:
    lines = [ln for ln in res.stderr.splitlines() if ln.strip()]
    assert lines, "a failure must say why on stderr"
    assert lines[-1].startswith("smoke failed: "), lines[-1]
    return lines[-1]


def test_client_good_run_starts_java_smoke_checks_fail_then_pass_and_ends(fake_server):
    # catches: a client that starts another lab, skips the failing check, checks before show (409),
    # never types the solution, or leaves the session open (memory would not come back)
    fake, base = fake_server
    fake.reset("good")
    res = run_client(base)
    assert res.returncode == 0, res.stderr + res.stdout
    assert step_names(res) == [
        "start", "terminal", "show", "check-fail", "fix", "check-pass", "end",
    ]
    first = res.stdout.splitlines()[0]
    assert re.fullmatch(r"ok start [0-9a-f-]+", first), first  # the workflow reads the sid here
    assert first.split()[2] == fake.sid
    assert [e for e in fake.events if e[0] == "create"] == [("create", LAB_ID, True)]
    assert fake.names().count("show") == 1
    assert [e[2] for e in fake.events if e[0] == "check"] == [False, True]
    assert fake.names().index("show") < fake.names().index("check")
    typed = [e for e in fake.events if e[0] == "input" and e[1]]
    assert typed, "the solution is typed in the terminal"
    assert [e for e in fake.events if e[0] == "end"] == [("end", fake.sid, True)]
    assert fake.names()[-1] == "end"
    assert_clean(res, fake)


@pytest.mark.parametrize(
    ("mode", "step"),
    [
        ("wrong_hint", "check-fail"),  # catches: a client that accepts any failed item
        ("no_hint", "check-fail"),  # catches: a client that ignores the hint (plain item) entirely
        ("passes_early", "check-fail"),  # catches: a check that passes the untouched task
        ("leak_in_check", "check-fail"),  # catches: no allow-list on the check answer (#454)
        ("typing_ignored", "check-pass"),  # catches: a client that never applies the solution
        ("ws_refused", "terminal"),  # catches: a client that goes on without a terminal
    ],
)
def test_client_failure_names_the_step_never_reports_it_ok_and_still_ends_the_session(
    fake_server, mode, step
):
    fake, base = fake_server
    fake.reset(mode)
    res = run_client(base)
    assert res.returncode == 1, res.stdout + res.stderr
    assert f"smoke failed: {step}:" in reason_line(res)
    assert step not in step_names(res), "the failing step is not reported as ok"
    assert "end" not in step_names(res)
    assert [e for e in fake.events if e[0] == "end"] == [("end", fake.sid, True)]
    assert_clean(res, fake)


def test_client_start_refused_fails_at_start_and_never_calls_end(fake_server):
    # catches: an end call for a session that never existed, a start failure under another step
    fake, base = fake_server
    fake.reset("create_404")
    res = run_client(base)
    assert res.returncode == 1
    assert "smoke failed: start:" in reason_line(res)
    assert "end" not in fake.names() and "check" not in fake.names()
    assert_clean(res, fake)


@pytest.mark.parametrize("missing", ["SMOKE_ID", "SMOKE_PASSWORD"])
def test_client_without_credentials_exits_2_naming_the_variable_and_asks_nothing(
    fake_server, missing
):
    # catches: a client that logs in with an empty password or takes credentials from argv
    fake, base = fake_server
    fake.reset("good")
    res = run_client(
        base,
        sid_env=None if missing == "SMOKE_ID" else SMOKE_ID,
        password=None if missing == "SMOKE_PASSWORD" else SMOKE_PASSWORD,
    )
    assert res.returncode == 2
    assert missing in res.stderr
    assert fake.events == []


# ===================== criterion 3c: check.sh in the real image


def _docker(*args: str, timeout: int = 600, check: bool = True, stdin: str | None = None):
    # bytes in and out: text mode would turn the script's line feeds into CRLF on Windows
    res = subprocess.run(
        ["docker", *args], capture_output=True, timeout=timeout,
        input=stdin.encode("utf-8") if stdin is not None else None,
    )
    res.stdout = res.stdout.decode("utf-8", "replace")
    res.stderr = res.stderr.decode("utf-8", "replace")
    if check:
        assert res.returncode == 0, f"docker {' '.join(args)} failed: {res.stderr}"
    return res


@pytest.fixture(scope="module")
def docker_available():
    if shutil.which("docker") is None:
        pytest.skip("docker is not installed")
    if _docker("info", check=False, timeout=60).returncode != 0:
        pytest.skip("the Docker daemon is not reachable")


_BUILT: dict[str, str] = {}


def _build_java_image() -> str:
    env_tag = os.environ.get("LF_LAB_JAVA_IMAGE")
    if env_tag:
        return env_tag
    if "tag" in _BUILT:
        return _BUILT["tag"]
    if "error" in _BUILT:
        raise AssertionError(_BUILT["error"])
    if not (JAVA_DIR / "Dockerfile").is_file():
        _BUILT["error"] = "labs/images/java/Dockerfile is missing"
        raise AssertionError(_BUILT["error"])
    cmd = ["docker", "build", "-t", EXAM_TAG]
    if os.environ.get("LF_APT_MIRRORS"):
        cmd += ["--build-arg", f"APT_MIRRORS={os.environ['LF_APT_MIRRORS']}"]
    cmd.append(str(JAVA_DIR))
    started = time.monotonic()
    reasons: list[str] = []
    for attempt, cap in enumerate(BUILD_CAPS, start=1):
        try:
            res = subprocess.run(cmd, capture_output=True, timeout=cap)
        except subprocess.TimeoutExpired as exc:
            partial = (exc.stdout or b"").decode("utf-8", "replace") + "\n"
            partial += (exc.stderr or b"").decode("utf-8", "replace")
            tail = "\n".join(partial.strip().splitlines()[-20:])
            reasons.append(f"attempt {attempt} timed out after {cap} s; last output:\n{tail}")
            continue  # only a timeout is retried
        if res.returncode == 0:
            _BUILT["tag"] = EXAM_TAG
            return EXAM_TAG
        out = res.stdout.decode("utf-8", "replace") + "\n" + res.stderr.decode("utf-8", "replace")
        tail = "\n".join(out.strip().splitlines()[-20:])
        reasons.append(f"attempt {attempt} failed (exit {res.returncode}); last output:\n{tail}")
        break  # a build that ran and failed is not retried
    _BUILT["error"] = (
        f"docker build of {EXAM_TAG} did not succeed ({round(time.monotonic() - started)} s "
        f"elapsed; caps {BUILD_CAPS[0]} s, then {BUILD_CAPS[1]} s after a timeout); "
        + "; ".join(reasons)
    )
    raise AssertionError(_BUILT["error"])


@pytest.fixture(scope="module")
def java_image(docker_available):
    return _build_java_image()


@pytest.fixture
def machine(java_image, request):
    out = _docker("info", "--format", "{{json .Runtimes}}", check=False, timeout=60).stdout
    try:
        runtimes = json.loads(out or "{}")
    except ValueError:
        runtimes = {}
    flag = ["--runtime=runsc"] if "runsc" in runtimes else []
    name = f"lf-exam-{uuid.uuid4().hex[:10]}"
    request.addfinalizer(
        lambda: subprocess.run(["docker", "rm", "-f", "-v", name], capture_output=True, timeout=120)
    )
    _docker(
        "run", "-d", "--name", name, *flag, "--log-driver", "none", "--network", "none",
        "--memory", "384m", "--memory-swap", "384m", "--cpus", "1", "--pids-limit", "256",
        "--cap-drop", "ALL", "--cap-add", "SETUID", "--cap-add", "SETGID",
        "--security-opt", "no-new-privileges",
        "--tmpfs", "/var/log/lf:size=16m,mode=0700",
        "--tmpfs", "/home/student:size=128m,mode=0755,uid=1001,gid=1001,exec",
        "--tmpfs", "/tmp:size=64m,mode=1777,exec",
        "--tmpfs", "/var/tmp:size=32m,mode=1777",
        "--tmpfs", "/run/lock:size=1m,mode=1777",
        "--tmpfs", "/var/mail:size=1m,mode=0755",
        "-e", "LF_BASE_PATH=/s/exam/term/",
        java_image,
    )
    deadline = time.time() + 40
    while time.time() < deadline:
        ready = _docker("exec", name, "test", "-f", "/home/student/.bashrc", check=False)
        if ready.returncode == 0:
            break
        time.sleep(0.5)
    else:
        raise AssertionError("the lab container never became ready")
    return name


def _interpreter(script: Path) -> str:
    first = text(script).split("\n", 1)[0]
    return [p for p in first[2:].split() if not p.endswith("/env")][-1]


def _as_root(machine: str, script: Path, timeout: int = 60):
    return _docker(
        "exec", "-i", machine, _interpreter(script), "-s",
        check=False, timeout=timeout, stdin=text(script),
    )


def _as_student(machine: str, script: Path):
    # a login shell, as the terminal is: the image's JVM options come from /etc/environment
    return _docker(
        "exec", "-i", machine, "su", "-", "student", "-c", f"{_interpreter(script)} -s",
        check=False, timeout=120, stdin=text(script),
    )


def _check(machine: str):
    from app.content import parse_check_output

    n_items = len(lab_data()["tasks"][0]["checklist"])
    start = time.time()
    res = _as_root(machine, task_dir() / "check.sh", timeout=60)
    took = time.time() - start
    assert took < 15, f"check.sh took {took:.1f} s at 384 MB and 1 CPU (spec P5: under 15 s)"
    return res, parse_check_output(res.stdout, res.returncode, n_items)


@pytest.mark.docker
def test_docker_untouched_task_fails_with_the_plain_file_is_missing_item(machine):
    # catches: a check that passes without the student's file, one that fails on item 2 first, a
    # missing file reported with a javac or JVM message instead of plain words
    assert _as_root(machine, task_dir() / "setup.sh").returncode == 0
    res, parsed = _check(machine)
    assert res.returncode != 0 and not parsed.passed, res.stdout
    assert not parsed.items[1].passed
    hint = (parsed.items[1].hint or "").lower()
    assert "missing" in hint, res.stdout
    for raw in ("exception", "javac", "cannot find", "error:", ".java:", "at java.", "stack"):
        assert raw not in res.stdout.lower(), f"raw tool wording {raw!r}: {res.stdout}"
    assert not re.search(r"^(C fail|C ok|X \d)", res.stdout, re.M), "lf-javacheck output leaked"


@pytest.mark.docker
def test_docker_the_solution_passes_every_item(machine):
    # catches: a solution.sh that does not solve its own task, a check.sh that never passes (the
    # deploy smoke would fail only after deploy), a pass that prints FAIL lines too
    assert _as_root(machine, task_dir() / "setup.sh").returncode == 0
    sol = _as_student(machine, task_dir() / "solution.sh")
    assert sol.returncode == 0, sol.stdout + sol.stderr
    res, parsed = _check(machine)
    assert res.returncode == 0 and parsed.passed, res.stdout + res.stderr
    assert "FAIL" not in res.stdout, res.stdout
    assert all(item.passed for item in parsed.items.values())


@pytest.mark.docker
def test_docker_the_check_is_repeatable_and_leaves_no_java_process(machine):
    # catches: a check that changes the student's files, one that leaves a JVM running (memory
    # would not come back inside the session)
    assert _as_root(machine, task_dir() / "setup.sh").returncode == 0
    assert _as_student(machine, task_dir() / "solution.sh").returncode == 0
    first, _ = _check(machine)
    second, parsed = _check(machine)
    assert first.stdout == second.stdout and parsed.passed
    left = _docker("exec", machine, "pgrep", "-x", "java", check=False)
    assert left.returncode == 1, f"java is still running: {left.stdout}"


@pytest.mark.docker
def test_docker_setup_restores_the_failing_state_after_the_solution(machine):
    # catches: a setup.sh that cannot reset the task (the smoke would pass vacuously the second
    # time, and a student who re-opens the task would keep the old answer)
    setup = task_dir() / "setup.sh"
    assert _as_root(machine, setup).returncode == 0
    assert _as_root(machine, setup).returncode == 0  # idempotent
    assert _as_student(machine, task_dir() / "solution.sh").returncode == 0
    assert _check(machine)[1].passed
    assert _as_root(machine, setup).returncode == 0
    res, parsed = _check(machine)
    assert not parsed.passed and "missing" in (parsed.items[1].hint or "").lower(), res.stdout
