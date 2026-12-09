"""Acceptance tests for issue #834: theory per lab and hints per task (P3 of the Java course, #831).

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 6 P3, plan
docs/superpowers/plans/2026-12-07-java-course.md "Global constraints" and task 3. Every id, name
and password below is fake. Database tests need a superuser DSN to a throwaway Postgres in
LF_TEST_DATABASE_URL and skip locally when it is absent (CI sets it and fails on any skip). The
loader tests need no database. No Docker.

CONTRACT (the issue and the plan are silent on some details; the implementation follows this).

Files: optional `theory.en.md` and `theory.he.md` next to `lab.yaml`; optional `hint.en.md` and
`hint.he.md` in a task folder. A lab "has theory" and a task "has a hint" only when BOTH language
files exist (one language alone is not a theory / a hint).

Loader (app.content)
  `Lab.has_theory: bool`, `Task.has_hint: bool`. A quiz task never has a hint (has_hint False).
  For `course: java` the lab is NOT loaded (an error of that lab, no exception) when
    - theory is missing, also when only one of the two language files exists: the error text
      mentions "theory";
    - a hands-on task lacks a hint (also when only one language exists): the error text mentions
      "hint" and the task id. A quiz task of a java lab needs no hint.
  Labs of `multi-engineering` need neither; they load with has_theory False / has_hint False and,
  when the files are there, with True.

API (student session, same auth as the other session routes: 401 without sign-in, 403
{"detail": "not_your_session"} for another student's session, 410 {"detail": "session_ended"}
for an ended session, 404 {"detail": "unknown_task"} for an unknown task id)
  GET  /api/sessions/{session}/theory
       -> 200 {"theory": {"en": str, "he": str}}; 404 {"detail": "no_theory"} when the lab has
       none. Available at once (no task shown, no attempt needed).
  POST /api/sessions/{session}/tasks/{task_id}/hint
       -> 200 {"hint": {"en": str, "he": str}}; 404 {"detail": "no_hint"} when the task has none
       (a quiz task, a task without files). It works on a task that is shown and has no attempt
       yet (unlike the solution). It stamps task_results.hint_viewed_at (timestamptz, null until
       the first view; migration 012_hint_viewed.sql) with now() on the first view of that task
       in that session and never moves it again. It changes nothing else: attempts, shown_at,
       passed_at, the task state, the score and the class status stay as they would be without
       the view, and it never makes the solution available.
  GET  /api/sessions/{session}/tasks: every entry of `tasks` gains `has_hint: bool`.

Teacher views
  GET /api/admin/students/<key> (and the same body elsewhere): every entry of `labs[].tasks[]`
  gains `hint_viewed_at`: an ISO 8601 timestamp with a time zone, or null (the earliest view
  over the student's sessions). `solution_viewed_at` is unchanged.
  GET /api/admin/class: every cell `cells[<lab id>]` gains `hint_viewed: bool` (true when the
  student opened the hint of at least one task of that lab in any session), next to the
  existing `solution_viewed`. A hint view changes neither `status` nor `flag` of the cell.
"""

import asyncio
import datetime as dt
import hashlib
import hmac
import itertools
import os
import stat
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

SCHEMA = "learning_factory"
APP_ROLE = "lf_app"
APP_PASSWORD = "test-only-" + "pw"  # throwaway test credential, not a secret
TEST_SECRET = "test-only-id-" + "secret"  # fixed, throwaway
COHORT_PASSWORD = "class-" + "password-1"  # throwaway
ADMIN_PASSWORD = "admin-" + "password-1"  # throwaway
TODAY = dt.datetime.now(dt.UTC).date()
DAY = dt.timedelta(days=1)

_n = itertools.count(1)

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
OWNER_SQL = REPO_ROOT / "labs" / "deploy" / "db" / "001-create-schema-and-role.sql"
REAL_CONTENT = REPO_ROOT / "labs" / "content"

ME = "multi-engineering"
JAVA = "java"

QUIZ = "01-quiz"
CODE1 = "02-code"
CODE2 = "03-code"


def theory_text(lab: str, lang: str) -> str:
    return f"THEORY-{lab}-{lang}: a box with a label\n\n```java\nint x = 1;\n```\n"


def hint_text(lab: str, tid: str, lang: str) -> str:
    return f"HINT-{lab}-{tid}-{lang}: look at the next step\n"


def _task_yaml(tid: str, kind: str) -> str:
    if kind == "quiz":
        return (
            f"  - id: {tid}\n    kind: quiz\n    question:\n      en: Which one?\n"
            "      he: איזה?\n    options:\n      - en: first\n        he: ראשון\n"
            "      - en: second\n        he: שני\n    correct: 1\n"
        )
    return (
        f"  - id: {tid}\n    kind: hands-on\n    checklist:\n      - en: Do it\n        he: לעשות\n"
    )


def write_lab(
    root: Path,
    lab_id: str,
    course: str | None,
    module: int,
    lesson: int,
    tasks=((CODE1, "hands-on"),),
    theory=("en", "he"),
    hints: dict | None = None,
    where: str = "test",
) -> Path:
    """A lab through the layout the loader reads. `theory`: the languages written; `hints`: a
    task id -> the languages written (default: both languages for every hands-on task)."""
    d = root / where / lab_id
    d.mkdir(parents=True)
    head = f"id: {lab_id}\n" + ("" if course is None else f"course: {course}\n")
    (d / "lab.yaml").write_text(
        head + f"title:\n  en: Title {lab_id}\n  he: כותרת {lab_id}\n"
        f"description:\n  en: About {lab_id}.\n  he: על {lab_id}.\n"
        "image: term\ntime_limit_min: 15\ninternet: false\nallow_domains: []\nsudo: false\n"
        f"status: published\nmodule: {module}\nlesson: {lesson}\ntasks:\n"
        + "".join(_task_yaml(tid, kind) for tid, kind in tasks),
        encoding="utf-8",
    )
    for lang in theory:
        (d / f"theory.{lang}.md").write_text(theory_text(lab_id, lang), encoding="utf-8")
    if hints is None:
        hints = {tid: ("en", "he") for tid, kind in tasks if kind == "hands-on"}
    for tid, kind in tasks:
        td = d / "tasks" / tid
        td.mkdir(parents=True)
        for lang in hints.get(tid, ()):
            (td / f"hint.{lang}.md").write_text(hint_text(lab_id, tid, lang), encoding="utf-8")
        if kind != "hands-on":
            continue
        for lang in ("en", "he"):
            (td / f"task.{lang}.md").write_text(f"# Task {tid}\n\nBODY-{tid}\n", encoding="utf-8")
            (td / f"solution.{lang}.md").write_text(f"SOLUTIONTEXT-{tid}\n", encoding="utf-8")
        (td / "setup.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (td / "check.sh").write_text(f"#!/bin/sh\n# CHECK-{tid}\nexit 0\n", encoding="utf-8")
        for name in ("setup.sh", "check.sh"):
            mode = (td / name).stat().st_mode
            (td / name).chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return d


JAVA_TASKS = ((QUIZ, "quiz"), (CODE1, "hands-on"), (CODE2, "hands-on"))

JAVA_LAB = "hint-java"
ME_BARE = "hint-me-bare"  # multi-engineering, no theory, no hints (like every real lab today)
ME_FULL = "hint-me-full"  # multi-engineering with theory and hints (optional there)


def write_content(root: Path) -> Path:
    write_lab(root, JAVA_LAB, JAVA, 1, 1, tasks=JAVA_TASKS)
    write_lab(root, ME_BARE, None, 1, 5, theory=(), hints={})
    write_lab(root, ME_FULL, ME, 1, 6)
    return root


# ---------------------------------------------------------------- loader (no database)


def _load(tmp_path: Path, **kw):
    from app.content import load_labs

    course = kw.pop("course", JAVA)
    lesson = 1 if course == JAVA else 5  # inside module 1 of that course
    write_lab(tmp_path, "lab-x", course, 1, lesson, where="c", **kw)
    return load_labs(tmp_path)


def test_java_lab_with_theory_and_hints_loads(tmp_path):
    result = _load(tmp_path, tasks=JAVA_TASKS)
    assert result.errors == {}, result.errors
    lab = result.labs["lab-x"]
    assert lab.has_theory is True
    by_id = {t.id: t for t in lab.tasks}
    assert by_id[CODE1].has_hint is True and by_id[CODE2].has_hint is True
    assert by_id[QUIZ].has_hint is False


def test_java_lab_without_theory_is_invalid(tmp_path):
    result = _load(tmp_path, theory=())
    assert "lab-x" not in result.labs
    assert any("theory" in e for e in result.errors["c/lab-x"]), result.errors


@pytest.mark.parametrize("have", [("en",), ("he",)])
def test_java_lab_with_one_theory_language_is_invalid(tmp_path, have):
    result = _load(tmp_path, theory=have)
    assert "lab-x" not in result.labs
    assert any("theory" in e for e in result.errors["c/lab-x"]), result.errors


def test_java_handson_without_hint_is_invalid(tmp_path):
    result = _load(tmp_path, tasks=JAVA_TASKS, hints={CODE1: ("en", "he")})  # CODE2 has none
    assert "lab-x" not in result.labs
    errors = result.errors["c/lab-x"]
    assert any("hint" in e and CODE2 in e for e in errors), errors
    assert not any(QUIZ in e for e in errors), "a quiz task needs no hint"


@pytest.mark.parametrize("have", [("en",), ("he",)])
def test_java_handson_with_one_hint_language_is_invalid(tmp_path, have):
    result = _load(tmp_path, hints={CODE1: have})
    assert "lab-x" not in result.labs
    assert any("hint" in e and CODE1 in e for e in result.errors["c/lab-x"])


def test_java_non_handson_task_without_a_hint_is_valid(tmp_path):
    result = _load(
        tmp_path, tasks=((QUIZ, "quiz"), (CODE1, "hands-on")), hints={CODE1: ("en", "he")}
    )
    assert result.errors == {}, result.errors
    assert {t.id: t.has_hint for t in result.labs["lab-x"].tasks} == {QUIZ: False, CODE1: True}


def test_java_lab_with_only_a_quiz_needs_only_theory(tmp_path):
    result = _load(tmp_path, tasks=((QUIZ, "quiz"),), hints={})
    assert result.errors == {}, result.errors


def test_multi_engineering_lab_without_theory_or_hints_still_loads(tmp_path):
    for i, course in enumerate((None, ME)):
        result = _load(tmp_path / str(i), course=course, theory=(), hints={}, tasks=JAVA_TASKS)
        assert result.errors == {}, result.errors
        lab = result.labs["lab-x"]
        assert lab.has_theory is False
        assert [t.has_hint for t in lab.tasks] == [False, False, False]


def test_multi_engineering_lab_with_theory_and_hints_has_them(tmp_path):
    result = _load(tmp_path, course=ME)
    assert result.errors == {}, result.errors
    lab = result.labs["lab-x"]
    assert lab.has_theory is True and lab.tasks[0].has_hint is True


def test_every_real_lab_still_loads_and_claims_nothing_it_lacks():
    from app.content import load_labs

    result = load_labs(REAL_CONTENT)
    assert result.errors == {}
    assert result.labs, "the real content tree loaded no lab"
    for lab in result.labs.values():
        assert lab.has_theory == all(
            (lab.path / f"theory.{lang}.md").is_file() for lang in ("en", "he")
        )
        for task in lab.tasks:
            tdir = lab.path / "tasks" / task.id
            expected = task.kind == "hands-on" and all(
                (tdir / f"hint.{lang}.md").is_file() for lang in ("en", "he")
            )
            assert task.has_hint == expected, f"{lab.id}/{task.id}"


# ---------------------------------------------------------------- database plumbing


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
    return f"10.200.{n // 250}.{n % 250 + 1}"


def uniq(label: str) -> str:
    return f"Fake {label} {next(_n)}-{time.monotonic_ns()}"


class FakeRuntime:
    """Starts and removes nothing for real. Setups succeed; a check prints `PASS 1` (exit 0)
    unless `passing` is switched off (then `FAIL 1 not yet`, exit 1)."""

    def __init__(self) -> None:
        self.passing = True

    async def start(self, spec):
        return str(spec["name"])

    async def remove(self, name):
        return None

    async def list_lab_containers(self):
        return []

    async def exec_script(self, name, script, timeout=None):
        from app.runtime import ExecResult

        text = script.decode() if isinstance(script, bytes) else script
        if "CHECK-" not in text:
            return ExecResult(0, "", False)
        if self.passing:
            return ExecResult(0, "PASS 1\n", False)
        return ExecResult(1, "FAIL 1 not yet\n", False)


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


class Student:
    def __init__(self, raw: str, name: str, cohort: int, course: str):
        self.raw, self.hash, self.name = raw, id_hash(raw), name
        self.cohort, self.course = cohort, course


class Env:
    def __init__(self, admin_dsn, client, runtime: FakeRuntime):
        self.admin_dsn = admin_dsn
        self.client = client
        self.app = client.app
        self.runtime = runtime
        self.cohorts: dict[str, int] = {}

    def sql(self, fn):
        return _run_as(self.admin_dsn, fn)

    def new_client(self):
        from fastapi.testclient import TestClient

        c = TestClient(self.app, base_url="https://testserver", client=(fresh_ip(), 50000))
        c.portal = self.client.portal  # the app's pool belongs to the lifespan client's loop
        return c

    def student(self, course: str = JAVA, cohort: int | None = None) -> Student:
        from argon2 import PasswordHasher

        raw = str(8340000000 + next(_n))  # own id range
        if cohort is None:
            if course not in self.cohorts:
                pw = PasswordHasher().hash(COHORT_PASSWORD)

                async def mk(conn):
                    return await conn.fetchval(
                        f"insert into {SCHEMA}.cohorts (name, password_hash, access_until, course) "
                        "values ($1, $2, $3, $4) returning id",
                        uniq("cohort"),
                        pw,
                        TODAY + 30 * DAY,
                        course,
                    )

                self.cohorts[course] = self.sql(mk)
            cohort = self.cohorts[course]
        s = Student(raw, uniq("student"), cohort, course)

        async def seed(conn):
            await conn.execute(
                f"insert into {SCHEMA}.students (id_hash, name, cohort_id) values ($1, $2, $3)",
                s.hash,
                s.name,
                cohort,
            )

        self.sql(seed)
        return s

    def login(self, s: Student):
        client = self.new_client()
        resp = client.post("/api/auth/login", json={"id": s.raw, "password": COHORT_PASSWORD})
        assert resp.status_code == 200, resp.text
        return client

    def owner(self, lab: str = JAVA_LAB, course: str = JAVA):
        """A signed-in student of that course with a running session of `lab`."""
        s = self.student(course)
        client = self.login(s)
        resp = client.post("/api/sessions", json={"lab_id": lab})
        assert resp.status_code in (200, 201), resp.text
        return Owner(client, resp.json()["id"], s)

    def admin(self):
        from argon2 import PasswordHasher

        name = f"fake-admin-{next(_n)}"
        pw = PasswordHasher().hash(ADMIN_PASSWORD)

        async def seed(conn):
            await conn.execute(
                f"insert into {SCHEMA}.admins (username, password_hash) values ($1, $2)", name, pw
            )

        self.sql(seed)
        client = self.new_client()
        body = {"username": name, "password": ADMIN_PASSWORD}
        resp = client.post("/api/auth/admin/login", json=body)
        assert resp.status_code == 200, resp.text
        return client

    def result(self, sid: str, tid: str) -> dict | None:
        async def go(conn):
            r = await conn.fetchrow(
                f"select * from {SCHEMA}.task_results where session_id = $1 and task_id = $2",
                uuid.UUID(sid),
                tid,
            )
            return dict(r) if r else None

        return self.sql(go)

    def backdate_hint(self, sid: str, tid: str) -> dt.datetime:
        old = dt.datetime.now(dt.UTC) - dt.timedelta(hours=3)

        async def go(conn):
            await conn.execute(
                f"update {SCHEMA}.task_results set hint_viewed_at = $3 "
                "where session_id = $1 and task_id = $2",
                uuid.UUID(sid),
                tid,
                old,
            )

        self.sql(go)
        return old

    def end(self, sid: str):
        async def go(conn):
            await conn.execute(
                f"update {SCHEMA}.lab_sessions set status = 'ended', ended_at = now(), "
                "end_reason = 'student' where id = $1",
                uuid.UUID(sid),
            )

        self.sql(go)

    def key(self, admin, s: Student) -> str:
        resp = admin.get("/api/admin/class", params={"cohort": s.cohort, "course": s.course})
        assert resp.status_code == 200, resp.text
        rows = [r for r in resp.json()["rows"] if r["name"] == s.name]
        assert len(rows) == 1, f"{s.name!r} is not in the class table exactly once"
        return rows[0]["key"]

    def page(self, admin, s: Student) -> dict:
        resp = admin.get(f"/api/admin/students/{self.key(admin, s)}")
        assert resp.status_code == 200, resp.text
        return resp.json()

    def cell(self, admin, s: Student, lab: str) -> dict:
        resp = admin.get("/api/admin/class", params={"cohort": s.cohort, "course": s.course})
        row = next(r for r in resp.json()["rows"] if r["name"] == s.name)
        return row["cells"][lab]


class Owner:
    def __init__(self, client, sid: str, student: Student):
        self.client, self.sid, self.student = client, sid, student

    def url(self, tail: str) -> str:
        return f"/api/sessions/{self.sid}{tail}"

    def show(self, tid: str):
        resp = self.client.post(self.url(f"/tasks/{tid}/show"))
        assert resp.status_code == 200, resp.text
        return resp

    def check(self, tid: str):
        resp = self.client.post(self.url(f"/tasks/{tid}/check"))
        assert resp.status_code == 200, resp.text
        return resp.json()

    def hint(self, tid: str):
        return self.client.post(self.url(f"/tasks/{tid}/hint"))

    def solution(self, tid: str):
        return self.client.post(self.url(f"/tasks/{tid}/solution"))

    def theory(self):
        return self.client.get(self.url("/theory"))

    def tasks(self) -> list[dict]:
        resp = self.client.get(self.url("/tasks"))
        assert resp.status_code == 200, resp.text
        return resp.json()["tasks"]


@pytest.fixture
def env(_db, monkeypatch, tmp_path, no_janitor):
    from fastapi.testclient import TestClient

    meminfo = tmp_path / "meminfo"
    meminfo.write_text(
        "MemTotal: 32768000 kB\nMemFree: 8192000 kB\nMemAvailable: 16384000 kB\nSwapTotal: 0 kB\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("LF_DATABASE_URL", _app_dsn(_db))
    monkeypatch.setenv("LF_ID_SECRET", TEST_SECRET)
    monkeypatch.setenv("LF_CONTENT_DIR", str(write_content(tmp_path / "content")))
    monkeypatch.setenv("LF_MEMINFO_PATH", str(meminfo))
    monkeypatch.setenv("LF_DOCKER_HOST", f"unix://{tmp_path / 'no-docker.sock'}")
    monkeypatch.setenv("LF_DISK_RESERVE_GB", "0")
    monkeypatch.setenv("LF_JANITOR_INTERVAL_S", "3600")
    monkeypatch.setenv("LF_MAX_TERM", "1000")
    for var in (
        "LF_TRUSTED_PROXY",
        "LF_MAX_CODE",
        "LF_MAX_JAVA",
        "LF_MEM_RESERVE_MB",
        "LF_HEARTBEAT_TIMEOUT_S",
        "LF_DISK_PATH",
        "LF_SETUP_TIMEOUT_S",
        "LF_CHECK_TIMEOUT_S",
        "LF_GOOGLE_CLIENT_ID",
        "LF_GOOGLE_CLIENT_SECRET",
        "LF_ADMIN_EMAILS",
        "LF_GOOGLE_REDIRECT_URI",
        "LF_ADMIN_PASSWORD_LOGIN",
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


@pytest.fixture
def admin(env):
    return env.admin()


# ---------------------------------------------------------------- migration


def test_hint_viewed_at_column_is_a_nullable_timestamptz(env):
    async def go(conn):
        return await conn.fetchrow(
            "select data_type, is_nullable from information_schema.columns "
            "where table_schema = $1 and table_name = 'task_results' "
            "and column_name = 'hint_viewed_at'",
            SCHEMA,
        )

    row = env.sql(go)
    assert row is not None, "task_results.hint_viewed_at is missing"
    assert row["data_type"] == "timestamp with time zone"
    assert row["is_nullable"] == "YES"


# ---------------------------------------------------------------- theory endpoint


def test_theory_endpoint(env):
    o = env.owner()
    resp = o.theory()
    assert resp.status_code == 200, resp.text
    theory = resp.json()["theory"]
    assert set(theory) == {"en", "he"}
    assert theory_text(JAVA_LAB, "en").strip() in theory["en"]
    assert theory_text(JAVA_LAB, "he").strip() in theory["he"]
    assert "-he" not in theory["en"] and "-en" not in theory["he"]


def test_theory_needs_no_shown_task_and_no_attempt(env):
    o = env.owner()
    assert o.theory().status_code == 200
    assert env.result(o.sid, CODE1) is None or env.result(o.sid, CODE1)["attempts"] == 0


def test_theory_of_an_optional_lab_that_has_it(env):
    o = env.owner(ME_FULL, ME)
    resp = o.theory()
    assert resp.status_code == 200, resp.text
    assert theory_text(ME_FULL, "en").strip() in resp.json()["theory"]["en"]


def test_lab_without_theory_answers_404_no_theory(env):
    o = env.owner(ME_BARE, ME)
    resp = o.theory()
    assert resp.status_code == 404, resp.text
    assert resp.json() == {"detail": "no_theory"}


def test_theory_of_another_students_session_is_refused(env):
    o = env.owner()
    other = env.login(env.student(JAVA))
    resp = other.get(o.url("/theory"))
    assert resp.status_code == 403, resp.text
    assert resp.json() == {"detail": "not_your_session"}
    assert "THEORY-" not in resp.text


def test_theory_needs_a_sign_in(env):
    o = env.owner()
    assert env.new_client().get(o.url("/theory")).status_code == 401


def test_theory_of_an_ended_session_is_410(env):
    o = env.owner()
    env.end(o.sid)
    assert o.theory().status_code == 410


# ---------------------------------------------------------------- hint endpoint


def test_hint_endpoint_returns_both_languages(env):
    o = env.owner()
    o.show(CODE1)
    resp = o.hint(CODE1)
    assert resp.status_code == 200, resp.text
    hint = resp.json()["hint"]
    assert set(hint) == {"en", "he"}
    assert hint_text(JAVA_LAB, CODE1, "en").strip() in hint["en"]
    assert hint_text(JAVA_LAB, CODE1, "he").strip() in hint["he"]


def test_each_task_serves_its_own_hint(env):
    o = env.owner()
    o.show(CODE1)
    o.show(CODE2)
    for tid in (CODE1, CODE2):
        hint = o.hint(tid).json()["hint"]
        assert f"-{tid}-en" in hint["en"] and f"-{tid}-he" in hint["he"]


def test_hint_endpoint_stamps_once(env):
    o = env.owner()
    o.show(CODE1)
    assert env.result(o.sid, CODE1)["hint_viewed_at"] is None
    before = dt.datetime.now(dt.UTC)
    assert o.hint(CODE1).status_code == 200
    first = env.result(o.sid, CODE1)["hint_viewed_at"]
    assert first is not None
    slack = dt.timedelta(seconds=60)  # the database clock may differ a little from this one
    assert before - slack <= first <= dt.datetime.now(dt.UTC) + slack
    old = env.backdate_hint(o.sid, CODE1)  # time passes: a re-stamp would show
    assert o.hint(CODE1).status_code == 200
    assert o.hint(CODE1).status_code == 200
    assert env.result(o.sid, CODE1)["hint_viewed_at"] == old


def test_viewing_one_hint_stamps_only_that_task(env):
    o = env.owner()
    o.show(CODE1)
    o.show(CODE2)
    assert o.hint(CODE1).status_code == 200
    assert env.result(o.sid, CODE1)["hint_viewed_at"] is not None
    assert env.result(o.sid, CODE2)["hint_viewed_at"] is None


def test_hint_before_any_attempt(env):
    o = env.owner()
    o.show(CODE1)
    assert env.result(o.sid, CODE1)["attempts"] == 0
    assert o.solution(CODE1).status_code == 403  # the solution is locked ...
    resp = o.hint(CODE1)  # ... the hint is not
    assert resp.status_code == 200, resp.text
    assert env.result(o.sid, CODE1)["hint_viewed_at"] is not None


def test_a_hint_view_never_counts_against_the_student(env):
    o = env.owner()
    o.show(CODE1)
    before = env.result(o.sid, CODE1)
    for _ in range(2):
        assert o.hint(CODE1).status_code == 200
    after = env.result(o.sid, CODE1)
    for col in ("attempts", "shown_at", "passed_at", "seconds"):
        if col in before:
            assert after[col] == before[col], col
    assert after["attempts"] == 0 and after["passed_at"] is None
    assert [t["state"] for t in o.tasks() if t["id"] == CODE1] == ["shown"]


def test_a_hint_view_does_not_unlock_the_solution(env):
    o = env.owner()
    o.show(CODE1)
    assert o.hint(CODE1).status_code == 200
    resp = o.solution(CODE1)
    assert resp.status_code == 403
    assert resp.json() == {"detail": "solution_locked"}
    assert "SOLUTIONTEXT" not in resp.text


def test_a_hint_view_adds_no_attempt_to_a_later_check(env):
    o = env.owner()
    o.show(CODE1)
    env.runtime.passing = False
    assert o.check(CODE1)["attempts"] == 1
    assert o.hint(CODE1).status_code == 200
    assert env.result(o.sid, CODE1)["attempts"] == 1
    env.runtime.passing = True
    res = o.check(CODE1)
    assert res["passed"] is True and res["attempts"] == 2
    assert env.result(o.sid, CODE1)["passed_at"] is not None


def test_hint_after_a_check_keeps_the_attempt_state(env):
    o = env.owner()
    o.show(CODE1)
    env.runtime.passing = False
    o.check(CODE1)
    before = env.result(o.sid, CODE1)
    assert o.hint(CODE1).status_code == 200
    after = env.result(o.sid, CODE1)
    assert (after["attempts"], after["passed_at"]) == (before["attempts"], before["passed_at"])
    assert after["hint_viewed_at"] is not None


def test_a_task_without_a_hint_answers_404_no_hint(env):
    o = env.owner(ME_BARE, ME)
    o.show(CODE1)
    resp = o.hint(CODE1)
    assert resp.status_code == 404, resp.text
    assert resp.json() == {"detail": "no_hint"}
    assert env.result(o.sid, CODE1)["attempts"] == 0


def test_a_quiz_task_answers_404_no_hint(env):
    o = env.owner()
    resp = o.hint(QUIZ)
    assert resp.status_code == 404, resp.text
    assert resp.json() == {"detail": "no_hint"}


def test_unknown_task_is_404_unknown_task(env):
    o = env.owner()
    resp = o.hint("99-nothing")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "unknown_task"}


def test_hint_of_an_optional_lab_that_has_it(env):
    o = env.owner(ME_FULL, ME)
    o.show(CODE1)
    resp = o.hint(CODE1)
    assert resp.status_code == 200, resp.text
    assert hint_text(ME_FULL, CODE1, "en").strip() in resp.json()["hint"]["en"]


def test_hint_of_another_students_session_is_refused(env):
    o = env.owner()
    o.show(CODE1)
    other = env.login(env.student(JAVA))
    resp = other.post(o.url(f"/tasks/{CODE1}/hint"))
    assert resp.status_code == 403, resp.text
    assert resp.json() == {"detail": "not_your_session"}
    assert "HINT-" not in resp.text
    assert env.result(o.sid, CODE1)["hint_viewed_at"] is None


def test_hint_needs_a_sign_in(env):
    o = env.owner()
    o.show(CODE1)
    resp = env.new_client().post(o.url(f"/tasks/{CODE1}/hint"))
    assert resp.status_code == 401
    assert env.result(o.sid, CODE1)["hint_viewed_at"] is None


def test_hint_of_an_ended_session_is_410(env):
    o = env.owner()
    o.show(CODE1)
    env.end(o.sid)
    assert o.hint(CODE1).status_code == 410


# ---------------------------------------------------------------- task list


def test_task_list_carries_has_hint(env):
    o = env.owner()
    assert {t["id"]: t["has_hint"] for t in o.tasks()} == {QUIZ: False, CODE1: True, CODE2: True}


def test_task_list_of_a_lab_without_hints_says_false(env):
    o = env.owner(ME_BARE, ME)
    tasks = o.tasks()
    assert tasks and all(t["has_hint"] is False for t in tasks)


def test_task_list_never_carries_hint_or_theory_text(env):
    o = env.owner()
    o.show(CODE1)
    text = o.client.get(o.url("/tasks")).text
    assert "HINT-" not in text and "THEORY-" not in text


# ---------------------------------------------------------------- teacher views


def parse(value: str) -> dt.datetime:
    got = dt.datetime.fromisoformat(value)
    assert got.tzinfo is not None, f"{value!r} has no time zone"
    return got


def page_task(body: dict, lab: str, tid: str) -> dict:
    lab_body = next(x for x in body["labs"] if x["id"] == lab)
    return next(t for t in lab_body["tasks"] if t["id"] == tid)


def test_hint_shown_to_teacher_on_the_student_page(env, admin):
    o = env.owner()
    o.show(CODE1)
    o.show(CODE2)
    body = env.page(admin, o.student)
    for tid in (CODE1, CODE2):
        assert page_task(body, JAVA_LAB, tid)["hint_viewed_at"] is None
    assert o.hint(CODE1).status_code == 200
    old = env.backdate_hint(o.sid, CODE1)
    body = env.page(admin, o.student)
    assert parse(page_task(body, JAVA_LAB, CODE1)["hint_viewed_at"]) == old
    assert page_task(body, JAVA_LAB, CODE2)["hint_viewed_at"] is None, "only the opened hint"
    assert page_task(body, JAVA_LAB, CODE1)["solution_viewed_at"] is None


def test_student_page_shows_a_hint_view_next_to_a_solution_view(env, admin):
    o = env.owner()
    o.show(CODE1)
    env.runtime.passing = False
    o.check(CODE1)
    assert o.hint(CODE1).status_code == 200
    assert o.solution(CODE1).status_code == 200
    task = page_task(env.page(admin, o.student), JAVA_LAB, CODE1)
    assert parse(task["hint_viewed_at"]) and parse(task["solution_viewed_at"])


def test_student_page_hint_view_is_per_student(env, admin):
    a = env.owner()
    b = env.owner()
    a.show(CODE1)
    b.show(CODE1)
    assert a.hint(CODE1).status_code == 200
    assert page_task(env.page(admin, b.student), JAVA_LAB, CODE1)["hint_viewed_at"] is None
    assert page_task(env.page(admin, a.student), JAVA_LAB, CODE1)["hint_viewed_at"] is not None


def test_hint_shown_to_teacher_in_the_class_table(env, admin):
    a, b = env.owner(), env.owner()
    for o in (a, b):
        o.show(CODE1)
    assert env.cell(admin, a.student, JAVA_LAB)["hint_viewed"] is False
    assert a.hint(CODE1).status_code == 200
    assert env.cell(admin, a.student, JAVA_LAB)["hint_viewed"] is True
    assert env.cell(admin, b.student, JAVA_LAB)["hint_viewed"] is False
    assert env.cell(admin, a.student, JAVA_LAB)["solution_viewed"] is False


def test_class_table_cells_of_other_labs_have_hint_viewed_false(env, admin):
    s = env.student(ME)  # a multi-engineering class: its labs carry no hint view
    table = admin.get("/api/admin/class", params={"cohort": s.cohort}).json()
    cells = next(r for r in table["rows"] if r["name"] == s.name)["cells"]
    assert cells and all(c["hint_viewed"] is False for c in cells.values())


def test_a_hint_view_changes_neither_status_nor_flag_nor_score(env, admin):
    with_hint, without = env.owner(), env.owner()
    for o in (with_hint, without):
        o.show(CODE1)
        env.runtime.passing = False
        o.check(CODE1)
    assert with_hint.hint(CODE1).status_code == 200
    a = env.cell(admin, with_hint.student, JAVA_LAB)
    b = env.cell(admin, without.student, JAVA_LAB)
    assert (a["status"], a["flag"]) == (b["status"], b["flag"])
    pa = env.page(admin, with_hint.student)
    pb = env.page(admin, without.student)
    for key in ("tasks_passed", "passed", "attempts"):
        la = next(x for x in pa["labs"] if x["id"] == JAVA_LAB)
        lb = next(x for x in pb["labs"] if x["id"] == JAVA_LAB)
        if key in la:
            assert la[key] == lb[key], key
    ta, tb = page_task(pa, JAVA_LAB, CODE1), page_task(pb, JAVA_LAB, CODE1)
    for key in ("passed", "attempts"):
        if key in ta:
            assert ta[key] == tb[key], key


def test_no_raw_id_or_hash_in_the_hint_views(env, admin):
    o = env.owner()
    o.show(CODE1)
    assert o.hint(CODE1).status_code == 200
    key = env.key(admin, o.student)
    texts = (
        admin.get("/api/admin/class", params={"cohort": o.student.cohort, "course": JAVA}).text,
        admin.get(f"/api/admin/students/{key}").text,
    )
    for text in texts:
        assert o.student.raw not in text and o.student.hash not in text
