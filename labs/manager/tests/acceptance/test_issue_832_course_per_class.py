"""Acceptance tests for issue #832: a course per lab and per class (P1 of the Java course, #831).

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 6 P1, plan
docs/superpowers/plans/2026-12-07-java-course.md "Global constraints" and task 1. Every id, name
and password below is fake. Database tests need a superuser DSN to a throwaway Postgres in
LF_TEST_DATABASE_URL and skip locally when it is absent (CI sets it and fails on any skip). The
loader tests need no database. No Docker.

CONTRACT (the issue and the plan are silent on some details; the implementation follows this).

Loader (app.content)
  COURSES == ("multi-engineering", "java"); DEFAULT_COURSE == "multi-engineering".
  COURSE_LESSONS maps a course to {module: (first lesson, last lesson)}. The multi-engineering
  entry keeps the old table {0: (1, 4), 1: (5, 14), 2: (15, 24), 3: (25, 33), 4: (34, 43),
  5: (44, 55), 6: (56, 63)}; java is {1: (1, 3), 2: (4, 6), 3: (7, 8), 4: (9, 10), 5: (11, 12),
  6: (13, 14), 7: (15, 16)}.
  `course:` in lab.yaml is optional; missing means multi-engineering. `Lab.course` is the string.
  A value that is not one of COURSES (also a different case, an empty string, a number) is an
  error of that lab and the lab is not loaded; the error text starts with "course:" and names
  both allowed values. Module and lesson are checked against the lab's own course table, with the
  existing wording: "lesson: 4 is outside module 1 range 1-3". A module that the course lacks
  (java module 0, multi-engineering module 7) is an error that starts with "module:".

Cohort (admin API, /api/admin/cohorts)
  POST accepts an optional `course` (default multi-engineering); 201 and the body carries
  `course`. An unknown course is 422 and creates nothing. GET list and every cohort body carry
  `course`. PATCH never changes the course: a body with a `course` key is refused with 422 (even
  the same value, even together with a valid change), and nothing in the cohort changes.
  Column cohorts.course (text, not null, default 'multi-engineering', check on the two values).

Student side: a student sees only the labs of the course of their own class.
  GET /api/labs lists published labs of that course only. POST /api/sessions for a lab of another
  course is 404 {"detail": "unknown_lab"}, byte-identical to a lab that does not exist, with no
  session row and no container started. GET /api/admin/students/<key> lists only that course's
  labs (the student's class decides).

Admin views take `?course=` (multi-engineering or java; default multi-engineering; any other
value is 422): GET /api/admin/class and /api/admin/class.csv list only that course's published
labs and only the students of classes of that course; GET /api/admin/live lists only live
sessions of students of classes of that course.
"""

import asyncio
import datetime as dt
import hashlib
import hmac
import itertools
import os
import re
import stat
import time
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

OLD_TABLE = {
    0: (1, 4),
    1: (5, 14),
    2: (15, 24),
    3: (25, 33),
    4: (34, 43),
    5: (44, 55),
    6: (56, 63),
}
JAVA_TABLE = {1: (1, 3), 2: (4, 6), 3: (7, 8), 4: (9, 10), 5: (11, 12), 6: (13, 14), 7: (15, 16)}

# lab id -> (course field written in lab.yaml or None, module, lesson, status)
LABS = {
    "crs-me-a": (None, 1, 5, "published"),  # no `course:` line at all
    "crs-me-b": (ME, 1, 6, "published"),
    "crs-j-a": (JAVA, 1, 1, "published"),
    "crs-j-b": (JAVA, 2, 4, "published"),
    "crs-j-draft": (JAVA, 2, 5, "draft"),
}
ME_LABS = {"crs-me-a", "crs-me-b"}
JAVA_LABS = {"crs-j-a", "crs-j-b"}  # the published Java labs


def write_lab(root: Path, lab_id, course, module, lesson, status="published", where=None) -> Path:
    """A lab through the layout the loader reads: <root>/<dir>/<lab id>/lab.yaml."""
    d = root / (where or "test") / lab_id
    d.mkdir(parents=True)
    head = f"id: {lab_id}\n" + ("" if course is None else f"course: {course}\n")
    (d / "lab.yaml").write_text(
        head + f"title:\n  en: Title {lab_id}\n  he: כותרת {lab_id}\n"
        f"description:\n  en: About {lab_id}.\n  he: על {lab_id}.\n"
        "image: term\ntime_limit_min: 15\ninternet: false\nallow_domains: []\nsudo: false\n"
        f"status: {status}\nmodule: {module}\nlesson: {lesson}\ntasks:\n"
        "  - id: 01-one\n    kind: hands-on\n    checklist:\n      - en: Do it\n"
        "        he: לעשות\n",
        encoding="utf-8",
    )
    td = d / "tasks" / "01-one"
    td.mkdir(parents=True)
    for lang in ("en", "he"):
        (td / f"task.{lang}.md").write_text("# Task\n\nBODY\n", encoding="utf-8")
        (td / f"solution.{lang}.md").write_text("SOLUTION-x\n", encoding="utf-8")
        if course == JAVA:  # spec section 6 P3: a java lab needs theory, a hands-on task a hint
            (d / f"theory.{lang}.md").write_text(f"# Theory {lab_id}\n", encoding="utf-8")
            (td / f"hint.{lang}.md").write_text("HINT-x\n", encoding="utf-8")
    (td / "setup.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (td / "check.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    for name in ("setup.sh", "check.sh"):
        mode = (td / name).stat().st_mode
        (td / name).chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return d


def write_content(root: Path) -> Path:
    for lab_id, (course, module, lesson, status) in LABS.items():
        write_lab(root, lab_id, course, module, lesson, status)
    return root


# ---------------------------------------------------------------- loader (no database)


def _load(tmp_path: Path, course, module, lesson):
    from app.content import load_labs

    write_lab(tmp_path, "lab-x", course, module, lesson, where="c")
    return load_labs(tmp_path)


def test_course_constants_and_lesson_tables():
    from app import content

    assert content.COURSES == (ME, JAVA)
    assert content.DEFAULT_COURSE == ME
    assert dict(content.COURSE_LESSONS) == {ME: OLD_TABLE, JAVA: JAVA_TABLE}


def test_missing_course_means_multi_engineering(tmp_path):
    result = _load(tmp_path, None, 1, 5)
    assert result.errors == {}
    assert result.labs["lab-x"].course == ME


def test_explicit_multi_engineering_and_java_load_with_their_course(tmp_path):
    from app.content import load_labs

    write_lab(tmp_path, "lab-me", ME, 2, 15, where="c")
    write_lab(tmp_path, "lab-ja", JAVA, 7, 16, where="c")
    result = load_labs(tmp_path)
    assert result.errors == {}
    assert result.labs["lab-me"].course == ME
    assert result.labs["lab-ja"].course == JAVA


def test_every_real_lab_loads_with_its_declared_course_or_multi_engineering():
    import yaml

    from app.content import load_labs

    result = load_labs(REAL_CONTENT)
    assert result.errors == {}
    assert result.labs, "the real content tree loaded no lab"
    declared = {}
    for path in REAL_CONTENT.rglob("lab.yaml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("id") in result.labs:
            declared[data["id"]] = data
    assert set(declared) == set(result.labs), "a loaded real lab has no lab.yaml"
    for lab_id, data in declared.items():
        want = data["course"] if "course" in data else ME
        assert result.labs[lab_id].course == want, lab_id
    assert any(lab.course == ME for lab in result.labs.values())


@pytest.mark.parametrize(
    ("module", "lesson"),
    [(1, 1), (1, 3), (2, 4), (2, 6), (3, 7), (4, 10), (5, 11), (6, 14), (7, 15), (7, 16)],
)
def test_java_lessons_inside_their_module_load(tmp_path, module, lesson):
    result = _load(tmp_path, JAVA, module, lesson)
    assert result.errors == {}, result.errors
    assert result.labs["lab-x"].course == JAVA


def test_java_lesson_out_of_range(tmp_path):
    result = _load(tmp_path, JAVA, 1, 4)
    assert "lab-x" not in result.labs
    assert "lesson: 4 is outside module 1 range 1-3" in result.errors["c/lab-x"]


@pytest.mark.parametrize(("module", "lesson"), [(1, 17), (7, 14), (2, 3), (3, 9)])
def test_java_lesson_in_the_wrong_module_is_refused(tmp_path, module, lesson):
    lo, hi = JAVA_TABLE[module]
    result = _load(tmp_path, JAVA, module, lesson)
    assert "lab-x" not in result.labs
    assert f"lesson: {lesson} is outside module {module} range {lo}-{hi}" in result.errors[
        "c/lab-x"
    ]


@pytest.mark.parametrize(("module", "lesson"), [(0, 1), (8, 1)])
def test_java_module_the_course_lacks_is_refused(tmp_path, module, lesson):
    result = _load(tmp_path, JAVA, module, lesson)
    assert "lab-x" not in result.labs
    assert any(e.startswith("module:") for e in result.errors["c/lab-x"]), result.errors


def test_multi_engineering_keeps_its_own_ranges(tmp_path):
    result = _load(tmp_path, None, 1, 4)  # lesson 4 is module 0's, not module 1's (5-14)
    assert "lab-x" not in result.labs
    assert "lesson: 4 is outside module 1 range 5-14" in result.errors["c/lab-x"]
    result = _load(tmp_path / "again", ME, 0, 4)
    assert result.errors == {}


def test_multi_engineering_has_no_module_7(tmp_path):
    result = _load(tmp_path, ME, 7, 15)
    assert "lab-x" not in result.labs
    assert any(e.startswith("module:") for e in result.errors["c/lab-x"]), result.errors


BAD_COURSES = ["python", "Java", "JAVA", "''", "5", "[java]", "multi_engineering"]


@pytest.mark.parametrize("bad", BAD_COURSES)
def test_unknown_course_rejected(tmp_path, bad):
    result = _load(tmp_path, bad, 1, 1)
    assert "lab-x" not in result.labs
    errors = result.errors["c/lab-x"]
    course_errors = [e for e in errors if e.startswith("course:")]
    assert course_errors, errors
    assert ME in course_errors[0] and JAVA in course_errors[0]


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
    return f"10.83.{n // 250}.{n % 250 + 1}"


def uniq(label: str) -> str:
    return f"Fake {label} {next(_n)}-{time.monotonic_ns()}"


def _client(app, ip: str):
    from fastapi.testclient import TestClient

    return TestClient(app, base_url="https://testserver", client=(ip, 50000))


class FakeRuntime:
    def __init__(self):
        self.started: list = []
        self.removed: list[str] = []

    async def start(self, spec):
        self.started.append(spec)
        return str(spec["name"])

    async def remove(self, name):
        self.removed.append(name)

    async def list_lab_containers(self):
        return []

    async def exec_script(self, name, script, timeout=None):
        from app.runtime import ExecResult

        return ExecResult(0, "", False)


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
    def __init__(self, raw: str, hashed: str, name: str, cohort: int, course: str):
        self.raw, self.hash, self.name = raw, hashed, name
        self.cohort, self.course = cohort, course


class Env:
    def __init__(self, admin_dsn, client, runtime):
        self.admin_dsn = admin_dsn
        self.client = client  # lifespan client, no session
        self.app = client.app
        self.runtime = runtime

    def sql(self, fn):
        return _run_as(self.admin_dsn, fn)

    def new_client(self):
        c = _client(self.app, fresh_ip())
        c.portal = self.client.portal  # the app's pool belongs to the lifespan client's loop
        return c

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

    def cohort(self, course: str | None = None, name: str | None = None) -> tuple[int, str]:
        """A cohort straight in SQL; `course` None leaves the column to its default."""
        from argon2 import PasswordHasher

        pw = PasswordHasher().hash(COHORT_PASSWORD)
        cname = name or uniq("cohort")

        async def seed(conn):
            if course is None:
                return await conn.fetchval(
                    f"insert into {SCHEMA}.cohorts (name, password_hash, access_until) "
                    "values ($1, $2, $3) returning id",
                    cname,
                    pw,
                    TODAY + 30 * DAY,
                )
            return await conn.fetchval(
                f"insert into {SCHEMA}.cohorts (name, password_hash, access_until, course) "
                "values ($1, $2, $3, $4) returning id",
                cname,
                pw,
                TODAY + 30 * DAY,
                course,
            )

        return self.sql(seed), cname

    def student(self, course: str | None = ME, cohort: int | None = None) -> Student:
        raw = str(8320000000 + next(_n))  # own id range
        if cohort is None:
            cohort, _ = self.cohort(course)
        s = Student(raw, id_hash(raw), uniq("student"), cohort, course or ME)

        async def seed(conn):
            await conn.execute(
                f"insert into {SCHEMA}.students (id_hash, name, cohort_id) values ($1, $2, $3)",
                s.hash,
                s.name,
                cohort,
            )

        self.sql(seed)
        return s

    def session(self, s: Student, lab: str, status: str = "running") -> str:
        async def seed(conn):
            return str(
                await conn.fetchval(
                    f"insert into {SCHEMA}.lab_sessions (student, lab_id, status, started_at) "
                    "values ($1, $2, $3, now() - interval '5 minutes') returning id",
                    s.hash,
                    lab,
                    status,
                )
            )

        return self.sql(seed)

    def login(self, s: Student):
        client = self.new_client()
        resp = client.post("/api/auth/login", json={"id": s.raw, "password": COHORT_PASSWORD})
        assert resp.status_code == 200, resp.text
        return client

    def key(self, admin, s: Student) -> str:
        resp = admin.get("/api/admin/class", params={"cohort": s.cohort, "course": s.course})
        assert resp.status_code == 200, resp.text
        rows = [r for r in resp.json()["rows"] if r["name"] == s.name]
        assert len(rows) == 1, f"{s.name!r} is not in the class table exactly once"
        return rows[0]["key"]

    def count(self, sql: str, *args) -> int:
        async def go(conn):
            return await conn.fetchval(sql, *args)

        return self.sql(go)


@pytest.fixture
def env(_db, monkeypatch, tmp_path, no_janitor):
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

    with _client(app, fresh_ip()) as c:
        runtime = FakeRuntime()
        app.state.runtime = runtime
        yield Env(_db, c, runtime)


@pytest.fixture
def admin(env):
    return env.admin()


@pytest.fixture
def clean(env):
    """An empty live list: other tests' sessions are ended in SQL."""

    async def go(conn):
        await conn.execute(
            f"update {SCHEMA}.lab_sessions set status = 'ended', ended_at = now(), "
            "end_reason = 'orphan' where status in ('starting', 'running')"
        )

    env.sql(go)
    return env


def _post_cohort(admin, **extra):
    body = {"name": uniq("cohort"), "password": COHORT_PASSWORD, "access_until": "2099-01-01"}
    body.update(extra)
    return admin.post("/api/admin/cohorts", json=body), body["name"]


# ---------------------------------------------------------------- cohort create and edit


def test_cohort_without_course_is_multi_engineering(env, admin):
    resp, _ = _post_cohort(admin)
    assert resp.status_code == 201, resp.text
    assert resp.json()["course"] == ME
    cid = resp.json()["id"]
    assert env.count(f"select course from {SCHEMA}.cohorts where id = $1", cid) == ME


def test_cohort_created_with_java_course(env, admin):
    resp, _ = _post_cohort(admin, course=JAVA)
    assert resp.status_code == 201, resp.text
    assert resp.json()["course"] == JAVA
    cid = resp.json()["id"]
    assert env.count(f"select course from {SCHEMA}.cohorts where id = $1", cid) == JAVA
    listed = {c["id"]: c for c in admin.get("/api/admin/cohorts").json()}
    assert listed[cid]["course"] == JAVA


def test_cohort_created_with_multi_engineering_course(env, admin):
    resp, _ = _post_cohort(admin, course=ME)
    assert resp.status_code == 201, resp.text
    assert resp.json()["course"] == ME


@pytest.mark.parametrize("bad", ["python", "Java", "", 5, ["java"]])
def test_cohort_with_unknown_course_is_422_and_creates_nothing(env, admin, bad):
    before = len(admin.get("/api/admin/cohorts").json())
    resp, _ = _post_cohort(admin, course=bad)
    assert resp.status_code == 422, resp.text
    assert len(admin.get("/api/admin/cohorts").json()) == before


def test_database_refuses_a_course_outside_the_two_values(env):
    import asyncpg

    with pytest.raises(asyncpg.CheckViolationError):
        env.cohort("python")


def test_a_cohort_row_without_course_gets_the_default(env):
    cid, _ = env.cohort(None)
    assert env.count(f"select course from {SCHEMA}.cohorts where id = $1", cid) == ME


def test_existing_cohort_list_shows_course(env, admin):
    cid, _ = env.cohort(None)
    listed = {c["id"]: c for c in admin.get("/api/admin/cohorts").json()}
    assert listed[cid]["course"] == ME


@pytest.mark.parametrize("start", [ME, JAVA])
@pytest.mark.parametrize("new", [ME, JAVA, "python"])
def test_cohort_course_fixed(env, admin, start, new):
    resp, _ = _post_cohort(admin, course=start)
    cid = resp.json()["id"]
    edit = admin.patch(f"/api/admin/cohorts/{cid}", json={"course": new})
    assert edit.status_code == 422, edit.text
    assert env.count(f"select course from {SCHEMA}.cohorts where id = $1", cid) == start


def test_cohort_course_with_another_valid_change_changes_nothing(env, admin):
    resp, name = _post_cohort(admin, course=JAVA)
    cid = resp.json()["id"]
    edit = admin.patch(f"/api/admin/cohorts/{cid}", json={"name": "Fake renamed", "course": ME})
    assert edit.status_code == 422, edit.text
    now = {c["id"]: c for c in admin.get("/api/admin/cohorts").json()}[cid]
    assert now["name"] == name and now["course"] == JAVA


def test_cohort_edit_without_course_still_works_and_keeps_course(env, admin):
    resp, _ = _post_cohort(admin, course=JAVA)
    cid = resp.json()["id"]
    edit = admin.patch(f"/api/admin/cohorts/{cid}", json={"name": uniq("renamed")})
    assert edit.status_code == 200, edit.text
    assert edit.json()["course"] == JAVA


# ---------------------------------------------------------------- catalog


def _catalog(client) -> list[str]:
    resp = client.get("/api/labs")
    assert resp.status_code == 200, resp.text
    return [x["id"] for x in resp.json()]


def test_catalog_shows_only_own_course(env):
    java = env.login(env.student(JAVA))
    assert set(_catalog(java)) == JAVA_LABS
    old = env.login(env.student(ME))
    assert set(_catalog(old)) == ME_LABS


def test_catalog_of_a_class_created_without_a_course_is_the_old_labs(env):
    old = env.login(env.student(None))  # cohorts.course left to its default
    assert set(_catalog(old)) == ME_LABS


def test_catalog_of_a_class_created_through_the_api_follows_its_course(env, admin):
    resp, _ = _post_cohort(admin, course=JAVA)
    s = env.student(JAVA, cohort=resp.json()["id"])
    assert set(_catalog(env.login(s))) == JAVA_LABS


# ---------------------------------------------------------------- session start


def _start(client, lab: str):
    return client.post("/api/sessions", json={"lab_id": lab})


def test_other_course_lab_is_not_found(env):
    old = env.student(ME)
    client = env.login(old)
    missing = _start(client, "crs-no-such-lab")
    assert missing.status_code == 404
    for lab in ("crs-j-a", "crs-j-b"):
        resp = _start(client, lab)
        assert resp.status_code == 404, resp.text
        assert resp.json() == {"detail": "unknown_lab"}
        assert (resp.status_code, resp.content) == (missing.status_code, missing.content)
    n = env.count(f"select count(*) from {SCHEMA}.lab_sessions where student = $1", old.hash)
    assert n == 0
    assert env.runtime.started == []


def test_java_student_cannot_start_a_multi_engineering_lab(env):
    java = env.student(JAVA)
    client = env.login(java)
    missing = _start(client, "crs-no-such-lab")
    for lab in sorted(ME_LABS):
        resp = _start(client, lab)
        assert resp.status_code == 404, resp.text
        assert (resp.status_code, resp.content) == (missing.status_code, missing.content)
    n = env.count(f"select count(*) from {SCHEMA}.lab_sessions where student = $1", java.hash)
    assert n == 0
    assert env.runtime.started == []


def test_students_start_labs_of_their_own_course(env):
    java = env.student(JAVA)
    resp = _start(env.login(java), "crs-j-a")
    assert resp.status_code in (200, 201), resp.text
    assert resp.json()["lab_id"] == "crs-j-a"
    old = env.student(ME)
    resp = _start(env.login(old), "crs-me-a")
    assert resp.status_code in (200, 201), resp.text
    assert resp.json()["lab_id"] == "crs-me-a"
    assert len(env.runtime.started) == 2


# ---------------------------------------------------------------- student page (teacher view)


def _page_labs(admin, env, s: Student) -> list[str]:
    resp = admin.get(f"/api/admin/students/{env.key(admin, s)}")
    assert resp.status_code == 200, resp.text
    return [lab["id"] for lab in resp.json()["labs"]]


def test_student_page_lists_only_the_course_of_the_class(env, admin):
    assert set(_page_labs(admin, env, env.student(JAVA))) == JAVA_LABS
    assert set(_page_labs(admin, env, env.student(ME))) == ME_LABS


# ---------------------------------------------------------------- admin views


def _table(admin, **params):
    resp = admin.get("/api/admin/class", params=params)
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_admin_views_filter_by_course_class_table(env, admin):
    j, m = env.student(JAVA), env.student(ME)
    java = _table(admin, course=JAVA)
    assert {x["id"] for x in java["labs"]} == JAVA_LABS
    names = {r["name"] for r in java["rows"]}
    assert j.name in names and m.name not in names
    old = _table(admin, course=ME)
    assert {x["id"] for x in old["labs"]} == ME_LABS
    names = {r["name"] for r in old["rows"]}
    assert m.name in names and j.name not in names


def test_class_table_without_course_is_multi_engineering(env, admin):
    j, m = env.student(JAVA), env.student(ME)
    table = _table(admin)
    assert {x["id"] for x in table["labs"]} == ME_LABS
    names = {r["name"] for r in table["rows"]}
    assert m.name in names and j.name not in names
    assert set(table["rows"][0]["cells"]) == ME_LABS


def test_class_table_cells_hold_only_the_course_labs(env, admin):
    env.student(JAVA)
    rows = _table(admin, course=JAVA)["rows"]
    assert rows
    assert all(set(r["cells"]) == JAVA_LABS for r in rows)


def test_class_table_csv_follows_course(env, admin):
    j, m = env.student(JAVA), env.student(ME)
    resp = admin.get("/api/admin/class.csv", params={"course": JAVA})
    assert resp.status_code == 200, resp.text
    text = resp.content.decode("utf-8-sig")
    header = text.splitlines()[0].split(",")
    assert set(header[3:]) == JAVA_LABS
    assert j.name in text and m.name not in text


def test_class_table_of_one_java_class(env, admin):
    j = env.student(JAVA)
    other = env.student(JAVA)
    table = _table(admin, course=JAVA, cohort=j.cohort)
    assert [r["name"] for r in table["rows"]] == [j.name]
    assert other.name not in {r["name"] for r in table["rows"]}


@pytest.mark.parametrize("bad", ["python", "Java", ""])
def test_class_table_unknown_course_is_422(env, admin, bad):
    assert admin.get("/api/admin/class", params={"course": bad}).status_code == 422
    assert admin.get("/api/admin/class.csv", params={"course": bad}).status_code == 422
    assert admin.get("/api/admin/live", params={"course": bad}).status_code == 422


def test_admin_views_filter_by_course_live_sessions(clean, admin):
    env = clean
    j, m = env.student(JAVA), env.student(ME)
    sj, sm = env.session(j, "crs-j-a"), env.session(m, "crs-me-a")

    def ids(**params):
        resp = admin.get("/api/admin/live", params=params)
        assert resp.status_code == 200, resp.text
        return {s["id"]: s for s in resp.json()["sessions"]}

    java = ids(course=JAVA)
    assert set(java) == {sj}
    assert java[sj]["lab_id"] == "crs-j-a" and java[sj]["name"] == j.name
    assert set(ids(course=ME)) == {sm}
    assert set(ids()) == {sm}  # the default is multi-engineering


def test_live_sessions_of_java_labs_show_their_title(clean, admin):
    env = clean
    j = env.student(JAVA)
    env.session(j, "crs-j-b")
    sessions = admin.get("/api/admin/live", params={"course": JAVA}).json()["sessions"]
    assert [s["lab_title"]["en"] for s in sessions] == ["Title crs-j-b"]


def test_admin_views_need_an_admin_with_course_too(env):
    anon = env.new_client()
    for path in ("/api/admin/class", "/api/admin/class.csv", "/api/admin/live"):
        assert anon.get(path, params={"course": JAVA}).status_code == 401
    student = env.login(env.student(JAVA))
    for path in ("/api/admin/class", "/api/admin/class.csv", "/api/admin/live"):
        assert student.get(path, params={"course": JAVA}).status_code == 403


def test_no_raw_id_in_course_filtered_views(clean, admin):
    env = clean
    j = env.student(JAVA)
    env.session(j, "crs-j-a")
    for path in ("/api/admin/class", "/api/admin/live"):
        text = admin.get(path, params={"course": JAVA}).text
        assert j.raw not in text and j.hash not in text
    assert re.fullmatch(r"[0-9a-f-]{36}", env.key(admin, j))
