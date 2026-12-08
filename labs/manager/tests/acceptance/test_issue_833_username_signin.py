"""Acceptance tests for issue #833: username sign-in for a class (P2 of the Java course, #831).

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 6 P2, plan
docs/superpowers/plans/2026-12-07-java-course.md "Global constraints", "Review focus" 1-2 and
task 2. Every username, id, name and password below is fake. Database tests need a superuser DSN
to a throwaway Postgres in LF_TEST_DATABASE_URL and skip locally when it is absent (CI sets it
and fails on any skip). The helper tests need no database. No Docker.

CONTRACT (the issue and the plan are silent on some details; the implementation follows this).

Helpers in app.auth (pinned by the plan)
  normalize_username(raw) -> str      strip, lowercase. Nothing else.
  valid_username(raw) -> bool         normalize_username(raw) matches ^[a-z][a-z0-9._-]{2,31}$
                                      (ASCII only: no other letters or digits).
  username_hash(raw, secret) -> str   hex HMAC-SHA256 (key = secret) of
                                      "u:" + normalize_username(raw); the same secret as id_hash.
                                      It is what students.id_hash holds for a username student.
  login_hash(raw, secret) -> tuple[str, str] | None
                                      (id_hash(raw), "id") when valid_id(raw); else
                                      (username_hash(raw), "username") when valid_username(raw);
                                      else None. A valid ID wins; the two shapes cannot overlap.

Cohort (admin API, /api/admin/cohorts)
  Column cohorts.signin (text, not null, default 'id', check in ('id', 'username')).
  POST accepts an optional `signin` (default "id"); 201 and the body carries `signin`; an unknown
  value (also another case, an empty string, a number) is 422 and creates nothing. GET list and
  every cohort body carry `signin`. PATCH never changes it: a body with a `signin` key is 422
  (even the same value, even next to a valid change) and nothing changes.

Student sign-in (POST /api/auth/login {"id", "password"}; the field keeps its name)
  The server hashes the input with login_hash and looks the hash up in students.id_hash. The row
  counts only when the kind of its class (cohorts.signin) is the kind of the input: a hash of
  one kind found in a class of the other kind is a failure. Every failure (unknown id or username,
  invalid shape, wrong password, wrong kind) is 401 {"detail": "invalid_credentials"}, byte for
  byte the same, with nothing that tells which part was wrong. 429 {"detail":
  "too_many_attempts"} and 403 account_disabled work as for IDs. Rate limiting counts per client
  IP and per login hash (spelling variants of one username are one key), as for IDs.

Import into a `username` class: lines "username, display name" (split at the first comma, the
  rest trimmed is the name, blank lines skipped, `line` is the 1-based line number as pasted).
  Same response shape as the ID import. Error codes: "invalid_username" (not valid_username),
  "missing_name", "duplicate_in_paste" (the same normalized username twice), "already_exists"
  (the hash is already a student in any class). An error row has a message that never repeats
  the username. Into an `id` class nothing changes: invalid_id for a username line.

Rename: POST /api/admin/students/{key}/username {"username": str}, admin only (401 / 403). 200
  and the student, with all rows that reference the hash (lab_sessions, task_results, lab_runs,
  lab_completions), moves to the hash of the new username in one transaction; name, note, class
  and flags stay. 404 unknown or malformed key. 422 for an invalid username or a missing field.
  409 when another student already has that username (any class). The student of an `id` class
  cannot be renamed: 409 or 422. After a refusal nothing moved. The old username is free again.
"""

import asyncio
import datetime as dt
import hashlib
import hmac
import itertools
import logging
import os
import re
import time
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest

SCHEMA = "learning_factory"
APP_ROLE = "lf_app"
APP_PASSWORD = "test-only-" + "pw"  # throwaway test credential, not a secret
TEST_SECRET = "test-only-id-" + "secret"  # fixed, throwaway
CLASS_PASSWORD = "class-" + "password-1"  # throwaway
OTHER_PASSWORD = "other-" + "password-2"  # throwaway
ADMIN_PASSWORD = "admin-" + "password-1"  # throwaway
TODAY = dt.datetime.now(dt.UTC).date()
DAY = dt.timedelta(days=1)

_n = itertools.count(1)

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
OWNER_SQL = REPO_ROOT / "labs" / "deploy" / "db" / "001-create-schema-and-role.sql"
REAL_CONTENT = REPO_ROOT / "labs" / "content"

INVALID = {"detail": "invalid_credentials"}
USERNAME_RE = re.compile(r"^[a-z][a-z0-9._-]{2,31}$")


def u_hash(raw: str) -> str:
    return hmac.new(
        TEST_SECRET.encode(), ("u:" + raw.strip().lower()).encode(), hashlib.sha256
    ).hexdigest()


def id_hash(raw: str) -> str:
    return hmac.new(TEST_SECRET.encode(), raw.lstrip("0").encode(), hashlib.sha256).hexdigest()


def uname(tag: str = "") -> str:
    """A fresh valid username that no other text of the exam contains."""
    return f"qz{tag}.{next(_n)}x{time.monotonic_ns() % 1_000_000}"


def fresh_id() -> str:
    return str(8330000000 + next(_n))


def fresh_ip() -> str:
    n = next(_n)
    return f"10.133.{n // 250}.{n % 250 + 1}"


def uniq(label: str) -> str:
    return f"Fake {label} {next(_n)}-{time.monotonic_ns()}"


# ---------------------------------------------------------------- helpers (no database)


def test_normalize_username_strips_and_lowercases():
    from app.auth import normalize_username

    assert normalize_username("Dana.K ") == "dana.k"
    assert normalize_username("  DANA_k-1\t") == "dana_k-1"
    assert normalize_username("dana.k") == "dana.k"
    assert normalize_username("dana k") == "dana k"  # inner spaces stay (and make it invalid)


@pytest.mark.parametrize(
    "raw",
    ["abc", "dana.k", "Dana.K ", " DANA.K", "a_b-c.d9", "a" + "b" * 31, "x1.2-3_4", "a.b"],
)
def test_valid_usernames(raw):
    from app.auth import valid_username

    assert valid_username(raw) is True


@pytest.mark.parametrize(
    "raw",
    [
        "1abc",
        "ab",
        "a" * 33,
        "dana k",
        "dana.k\nx",
        ".abc",
        "-abc",
        "_abc",
        "dana@k",
        "dana/k",
        "דנהכהן",
        "dana٣٤",  # Arabic-Indic digits
        "",
        "   ",
        "123456789",
    ],
)
def test_invalid_usernames(raw):
    from app.auth import valid_username

    assert valid_username(raw) is False


def test_username_hash_is_a_keyed_hash_of_u_prefix_and_the_normalized_name():
    from app.auth import id_hash as app_id_hash
    from app.auth import username_hash

    assert username_hash("Dana.K ", TEST_SECRET) == u_hash("dana.k")
    assert username_hash("dana.k", TEST_SECRET) == u_hash("dana.k")
    assert username_hash("dana.k", TEST_SECRET) != username_hash("dana.k", TEST_SECRET + "x")
    assert username_hash("dana.k", TEST_SECRET) != username_hash("dana.j", TEST_SECRET)
    # Not the bare name, and not an id hash of anything
    bare = hmac.new(TEST_SECRET.encode(), b"dana.k", hashlib.sha256).hexdigest()
    assert username_hash("dana.k", TEST_SECRET) != bare
    assert username_hash("dana.k", TEST_SECRET) != app_id_hash("dana.k", TEST_SECRET)


def test_login_hash_picks_the_kind_by_shape():
    from app.auth import login_hash

    assert login_hash("123456789", TEST_SECRET) == (id_hash("123456789"), "id")
    assert login_hash(" 00123 456 ", TEST_SECRET) == (id_hash("123456"), "id")
    assert login_hash("Dana.K ", TEST_SECRET) == (u_hash("dana.k"), "username")
    for bad in ("ab", "dana k", "1abc", "", "   ", "dana@k", "a" * 33):
        assert login_hash(bad, TEST_SECRET) is None, bad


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


def _client(app, ip: str):
    from fastapi.testclient import TestClient

    return TestClient(app, base_url="https://testserver", client=(ip, 50000))


class FakeRuntime:
    def __init__(self):
        self.started: list = []

    async def start(self, spec):
        self.started.append(spec)
        return str(spec["name"])

    async def remove(self, name):
        pass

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


TABLES = ("lab_sessions", "task_results", "lab_runs", "lab_completions")


class Env:
    def __init__(self, admin_dsn, client):
        self.admin_dsn = admin_dsn
        self.client = client  # lifespan client, no session
        self.app = client.app

    def sql(self, fn):
        return _run_as(self.admin_dsn, fn)

    def new_client(self, ip: str | None = None):
        c = _client(self.app, ip or fresh_ip())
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
        resp = client.post(
            "/api/auth/admin/login", json={"username": name, "password": ADMIN_PASSWORD}
        )
        assert resp.status_code == 200, resp.text
        return client

    def cohort(self, admin, signin: str = "username", password: str = CLASS_PASSWORD) -> int:
        body = {
            "name": uniq("cohort"),
            "password": password,
            "access_until": "2099-01-01",
            "signin": signin,
        }
        resp = admin.post("/api/admin/cohorts", json=body)
        assert resp.status_code == 201, resp.text
        return resp.json()["id"]

    def sql_cohort(self, signin: str, password: str = CLASS_PASSWORD) -> int:
        """A cohort straight in SQL (the way to make a student of the wrong kind in a class)."""
        from argon2 import PasswordHasher

        pw = PasswordHasher().hash(password)

        async def seed(conn):
            return await conn.fetchval(
                f"insert into {SCHEMA}.cohorts (name, password_hash, access_until, signin) "
                "values ($1, $2, $3, $4) returning id",
                uniq("sqlcohort"),
                pw,
                TODAY + 30 * DAY,
                signin,
            )

        return self.sql(seed)

    def sql_student(self, cohort: int, h: str, name: str | None = None) -> str:
        name = name or uniq("student")

        async def seed(conn):
            await conn.execute(
                f"insert into {SCHEMA}.students (id_hash, name, cohort_id) values ($1, $2, $3)",
                h,
                name,
                cohort,
            )

        self.sql(seed)
        return name

    def imp(self, admin, cid: int, text: str) -> dict:
        resp = admin.post(f"/api/admin/cohorts/{cid}/import", json={"text": text})
        assert resp.status_code == 200, resp.text
        return resp.json()

    def student(self, admin, cid: int, username: str | None = None, name: str | None = None):
        """A student of a username class made by the real import; (username, name)."""
        username = username or uname()
        name = name or uniq("student")
        out = self.imp(admin, cid, f"{username}, {name}")
        assert out["added"] == 1, out
        return username, name

    def key(self, admin, cid: int, name: str) -> str:
        resp = admin.get(f"/api/admin/cohorts/{cid}/students")
        assert resp.status_code == 200, resp.text
        rows = [r for r in resp.json() if r["name"] == name]
        assert len(rows) == 1, f"{name!r} is not in the class exactly once"
        return rows[0]["key"]

    def login(self, raw: str, password: str = CLASS_PASSWORD, ip: str | None = None):
        return self.new_client(ip).post("/api/auth/login", json={"id": raw, "password": password})

    def progress(self, h: str, lab: str = "fake-lab-a") -> None:
        """An ended and a running session, and one row in each progress table, for hash `h`."""

        async def seed(conn):
            ended = await conn.fetchval(
                f"insert into {SCHEMA}.lab_sessions "
                "(student, lab_id, status, started_at, ended_at) "
                "values ($1, $2, 'ended', now() - interval '1 hour', "
                "now() - interval '30 minutes') returning id",
                h,
                lab,
            )
            await conn.execute(
                f"insert into {SCHEMA}.lab_sessions (student, lab_id, status, started_at) "
                "values ($1, $2, 'running', now() - interval '5 minutes')",
                h,
                lab,
            )
            await conn.execute(
                f"insert into {SCHEMA}.task_results "
                "(student, lab_id, session_id, task_id, shown_at, passed_at, attempts) "
                "values ($1, $2, $3, '01-one', now(), now(), 2)",
                h,
                lab,
                ended,
            )
            await conn.execute(
                f"insert into {SCHEMA}.lab_runs (student, lab_id, session_id, first_completion) "
                "values ($1, $2, $3, true)",
                h,
                lab,
                ended,
            )
            await conn.execute(
                f"insert into {SCHEMA}.lab_completions (student, lab_id) values ($1, $2)", h, lab
            )

        self.sql(seed)

    def counts(self, h: str) -> dict[str, int]:
        async def go(conn):
            out = {}
            for t in TABLES:
                out[t] = await conn.fetchval(
                    f"select count(*) from {SCHEMA}.{t} where student = $1", h
                )
            out["students"] = await conn.fetchval(
                f"select count(*) from {SCHEMA}.students where id_hash = $1", h
            )
            return out

        return self.sql(go)

    def student_rows(self, cid: int):
        async def go(conn):
            return await conn.fetch(f"select * from {SCHEMA}.students where cohort_id = $1", cid)

        return self.sql(go)

    def scalar(self, sql: str, *args):
        async def go(conn):
            return await conn.fetchval(sql, *args)

        return self.sql(go)

    def dump_everything(self) -> str:
        """Every row of every table in the schema, as text."""

        async def go(conn):
            tables = await conn.fetch(
                "select table_name from information_schema.tables "
                "where table_schema = $1 and table_type = 'BASE TABLE'",
                SCHEMA,
            )
            out = []
            for t in tables:
                rows = await conn.fetch(
                    f'select row_to_json(x)::text as j from {SCHEMA}."{t["table_name"]}" x'
                )
                out += [r["j"] for r in rows]
            return "\n".join(out)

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
    monkeypatch.setenv("LF_CONTENT_DIR", str(REAL_CONTENT))
    monkeypatch.setenv("LF_MEMINFO_PATH", str(meminfo))
    monkeypatch.setenv("LF_DOCKER_HOST", f"unix://{tmp_path / 'no-docker.sock'}")
    monkeypatch.setenv("LF_DISK_RESERVE_GB", "0")
    monkeypatch.setenv("LF_JANITOR_INTERVAL_S", "3600")
    for var in (
        "LF_TRUSTED_PROXY",
        "LF_MAX_TERM",
        "LF_MAX_CODE",
        "LF_MAX_JAVA",
        "LF_MEM_RESERVE_MB",
        "LF_LOGIN_IP_LIMIT",
        "LF_LOGIN_ID_LIMIT",
        "LF_GOOGLE_CLIENT_ID",
        "LF_GOOGLE_CLIENT_SECRET",
        "LF_ADMIN_EMAILS",
        "LF_GOOGLE_REDIRECT_URI",
        "LF_ADMIN_PASSWORD_LOGIN",
    ):
        monkeypatch.delenv(var, raising=False)
    from app.main import app

    with _client(app, fresh_ip()) as c:
        app.state.runtime = FakeRuntime()
        yield Env(_db, c)


@pytest.fixture
def admin(env):
    return env.admin()


def shape(resp) -> tuple[int, bytes]:
    return resp.status_code, resp.content


# ---------------------------------------------------------------- the class sign-in kind


def test_cohort_signin_defaults_to_id(env, admin):
    body = {"name": uniq("cohort"), "password": CLASS_PASSWORD, "access_until": "2099-01-01"}
    resp = admin.post("/api/admin/cohorts", json=body)
    assert resp.status_code == 201, resp.text
    assert resp.json()["signin"] == "id"
    cid = resp.json()["id"]
    assert env.scalar(f"select signin from {SCHEMA}.cohorts where id = $1", cid) == "id"


@pytest.mark.parametrize("kind", ["id", "username"])
def test_signin_is_set_at_create(env, admin, kind):
    cid = env.cohort(admin, kind)
    assert env.scalar(f"select signin from {SCHEMA}.cohorts where id = $1", cid) == kind
    listed = {c["id"]: c for c in admin.get("/api/admin/cohorts").json()}
    assert listed[cid]["signin"] == kind


@pytest.mark.parametrize("bad", ["email", "Username", "ID", "", 5, ["username"]])
def test_unknown_signin_is_422_and_creates_nothing(env, admin, bad):
    before = len(admin.get("/api/admin/cohorts").json())
    body = {
        "name": uniq("cohort"),
        "password": CLASS_PASSWORD,
        "access_until": "2099-01-01",
        "signin": bad,
    }
    assert admin.post("/api/admin/cohorts", json=body).status_code == 422
    assert len(admin.get("/api/admin/cohorts").json()) == before


def test_database_refuses_a_signin_outside_the_two_values(env):
    import asyncpg

    with pytest.raises(asyncpg.CheckViolationError):
        env.sql_cohort("email")


def test_a_cohort_row_without_signin_gets_id(env):
    from argon2 import PasswordHasher

    pw = PasswordHasher().hash(CLASS_PASSWORD)

    async def seed(conn):
        return await conn.fetchval(
            f"insert into {SCHEMA}.cohorts (name, password_hash, access_until) "
            "values ($1, $2, $3) returning signin",
            uniq("cohort"),
            pw,
            TODAY + DAY,
        )

    assert env.sql(seed) == "id"


@pytest.mark.parametrize("start", ["id", "username"])
@pytest.mark.parametrize("new", ["id", "username", "email"])
def test_signin_is_not_editable(env, admin, start, new):
    cid = env.cohort(admin, start)
    edit = admin.patch(f"/api/admin/cohorts/{cid}", json={"signin": new})
    assert edit.status_code == 422, edit.text
    assert env.scalar(f"select signin from {SCHEMA}.cohorts where id = $1", cid) == start


def test_signin_next_to_another_change_changes_nothing(env, admin):
    cid = env.cohort(admin, "username")
    before = {c["id"]: c for c in admin.get("/api/admin/cohorts").json()}[cid]
    edit = admin.patch(f"/api/admin/cohorts/{cid}", json={"name": "Fake renamed", "signin": "id"})
    assert edit.status_code == 422, edit.text
    assert {c["id"]: c for c in admin.get("/api/admin/cohorts").json()}[cid] == before


def test_editing_without_signin_still_works_and_keeps_it(env, admin):
    cid = env.cohort(admin, "username")
    edit = admin.patch(f"/api/admin/cohorts/{cid}", json={"name": uniq("renamed")})
    assert edit.status_code == 200, edit.text
    assert edit.json()["signin"] == "username"


# ---------------------------------------------------------------- username class sign-in


def test_username_class_signin(env, admin):
    cid = env.cohort(admin, "username")
    user = uname("dana")
    out = env.imp(admin, cid, f"{user.upper()}, Fake Dana K")  # imported with capitals
    assert out["added"] == 1
    # typed with other capitals and a trailing space
    resp = env.login(user.title() + " ")
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"kind": "student", "name": "Fake Dana K"}
    for spelling in (user, user.upper(), f"  {user}", f"{user}\t"):
        assert env.login(spelling).status_code == 200, spelling


def test_the_signed_in_username_student_is_a_student_with_a_session(env, admin):
    cid = env.cohort(admin, "username")
    user, name = env.student(admin, cid)
    client = env.new_client()
    assert (
        client.post("/api/auth/login", json={"id": user, "password": CLASS_PASSWORD}).status_code
        == 200
    )
    me = client.get("/api/auth/me")
    assert me.status_code == 200 and me.json() == {"kind": "student", "name": name}
    assert client.get("/api/labs").status_code == 200


def test_username_class_wrong_password_is_refused(env, admin):
    cid = env.cohort(admin, "username")
    user, _ = env.student(admin, cid)
    resp = env.login(user, "wrong-" + "password")
    assert resp.status_code == 401 and resp.json() == INVALID


def test_username_student_of_a_disabled_account_is_refused_like_an_id(env, admin):
    cid = env.cohort(admin, "username")
    user, name = env.student(admin, cid)

    async def off(conn):
        await conn.execute(
            f"update {SCHEMA}.students set disabled = true where id_hash = $1", u_hash(user)
        )

    env.sql(off)
    resp = env.login(user)
    assert resp.status_code == 403 and resp.json() == {"detail": "account_disabled"}


def test_username_class_does_not_use_another_classes_password(env, admin):
    mine = env.cohort(admin, "username", password=CLASS_PASSWORD)
    other = env.cohort(admin, "username", password=OTHER_PASSWORD)
    a, _ = env.student(admin, mine)
    b, _ = env.student(admin, other)
    assert env.login(a, CLASS_PASSWORD).status_code == 200
    assert env.login(a, OTHER_PASSWORD).status_code == 401
    assert env.login(b, OTHER_PASSWORD).status_code == 200
    assert env.login(b, CLASS_PASSWORD).status_code == 401


# ---------------------------------------------------------------- wrong kind


def test_wrong_kind_same_error(env, admin):
    id_cls = env.cohort(admin, "id", password=OTHER_PASSWORD)
    user_cls = env.cohort(admin, "username", password=CLASS_PASSWORD)
    digits = fresh_id()
    env.imp(admin, id_cls, f"{digits}, Fake Id Student")
    user, _ = env.student(admin, user_cls)

    baseline = env.login(digits, "wrong-" + "password")  # a real student, wrong password
    assert baseline.status_code == 401 and baseline.json() == INVALID

    cases = {
        # a username typed at an id class: the id class's own password, no such student
        "username with the id class password": env.login(uname(), OTHER_PASSWORD),
        # digits typed at a username class: the username class's password, no such student
        "digits with the username class password": env.login(fresh_id(), CLASS_PASSWORD),
        # a real username student with a wrong password
        "username, wrong password": env.login(user, "wrong-" + "password"),
        # shapes that are neither an id nor a username
        "too short": env.login("ab", CLASS_PASSWORD),
        "inner space": env.login("dana k", CLASS_PASSWORD),
        "starts with a digit": env.login("1abc", CLASS_PASSWORD),
        "empty": env.login("", CLASS_PASSWORD),
        "33 characters": env.login("q" * 33, CLASS_PASSWORD),
    }
    for label, resp in cases.items():
        assert shape(resp) == shape(baseline), label


def test_a_student_row_in_a_class_of_the_other_kind_is_a_wrong_password(env, admin):
    """The hash is found but the class is of the other kind: the sign-in fails as any other."""
    id_cls = env.sql_cohort("id", password=CLASS_PASSWORD)
    user_cls = env.sql_cohort("username", password=CLASS_PASSWORD)
    digits, user = fresh_id(), uname()
    env.sql_student(user_cls, id_hash(digits))  # an ID student in a username class
    env.sql_student(id_cls, u_hash(user))  # a username student in an ID class
    baseline = env.login(fresh_id(), "wrong-" + "password")
    assert baseline.status_code == 401 and baseline.json() == INVALID
    assert shape(env.login(digits, CLASS_PASSWORD)) == shape(baseline)
    assert shape(env.login(user, CLASS_PASSWORD)) == shape(baseline)
    assert shape(env.login(user.upper() + " ", CLASS_PASSWORD)) == shape(baseline)


def test_wrong_kind_leaves_no_session(env, admin):
    user_cls = env.sql_cohort("username", password=CLASS_PASSWORD)
    digits = fresh_id()
    env.sql_student(user_cls, id_hash(digits))
    client = env.new_client()
    resp = client.post("/api/auth/login", json={"id": digits, "password": CLASS_PASSWORD})
    assert resp.status_code == 401
    assert "set-cookie" not in resp.headers
    assert client.get("/api/auth/me").status_code == 401


# ---------------------------------------------------------------- id classes unchanged


def test_id_class_unchanged(env, admin):
    cid = env.cohort(admin, "id")
    raw = fresh_id()
    norm = raw
    messy = f" 00{norm[:4]} {norm[4:]} "
    out = env.imp(admin, cid, f"{messy}, Fake Id Student")
    assert out["added"] == 1
    assert [r["id_hash"] for r in env.student_rows(cid)] == [id_hash(raw)]
    resp = env.login(raw)
    assert resp.status_code == 200 and resp.json() == {"kind": "student", "name": "Fake Id Student"}
    assert env.login(raw, "wrong-" + "password").status_code == 401


def test_id_class_import_still_refuses_usernames_as_invalid_id(env, admin):
    cid = env.cohort(admin, "id")
    user = uname()
    out = env.imp(admin, cid, f"{user}, Fake Name\n{fresh_id()}, Fake Good")
    assert out["added"] == 1
    bad = out["rows"][0]
    assert bad["line"] == 1 and bad["status"] == "error" and bad["code"] == "invalid_id"
    assert user not in str(out)
    assert env.student_rows(cid) and len(env.student_rows(cid)) == 1


def test_username_typed_at_an_id_class_never_signs_in(env, admin):
    cid = env.cohort(admin, "id")
    env.imp(admin, cid, f"{fresh_id()}, Fake Id Student")
    resp = env.login(uname())
    assert resp.status_code == 401 and resp.json() == INVALID


# ---------------------------------------------------------------- import


def test_username_import_adds_and_reports_one_row_per_line(env, admin):
    cid = env.cohort(admin, "username")
    a, b = uname(), uname()
    out = env.imp(admin, cid, f"\n{a}, Fake Alpha\n{b},Fake, Beta  \n\n")
    assert out["added"] == 2
    assert [(r["line"], r["status"]) for r in out["rows"]] == [(2, "added"), (3, "added")]
    names = sorted(s["name"] for s in admin.get(f"/api/admin/cohorts/{cid}/students").json())
    assert names == ["Fake Alpha", "Fake, Beta"]
    assert env.login(a).status_code == 200 and env.login(b).status_code == 200


def test_username_import_rules(env, admin):
    cid = env.cohort(admin, "username")
    good = uname()
    bad = ["1qzx9", "qz", "q" * 33, "dana qzk"]  # digit first, too short, too long, a space
    text = f"{good}, Fake Good\n" + "\n".join(f"{b}, Fake Bad" for b in bad) + "\n"
    resp = admin.post(f"/api/admin/cohorts/{cid}/import", json={"text": text})
    assert resp.status_code == 200, resp.text
    out = resp.json()
    assert out["added"] == 1
    assert [(r["line"], r["status"]) for r in out["rows"]] == [
        (1, "added"),
        (2, "error"),
        (3, "error"),
        (4, "error"),
        (5, "error"),
    ]
    for row in out["rows"][1:]:
        assert row["code"] == "invalid_username"
        assert row["message"].strip()
    # never echoed, not even in part
    low = resp.text.lower()
    for b in bad:
        assert b not in low, f"{b!r} is echoed"
    assert good not in low
    assert [s["name"] for s in admin.get(f"/api/admin/cohorts/{cid}/students").json()] == [
        "Fake Good"
    ]


def test_username_import_refuses_an_id_as_a_username(env, admin):
    cid = env.cohort(admin, "username")
    out = env.imp(admin, cid, "123456789, Fake Name")
    assert out["added"] == 0
    assert out["rows"][0]["code"] == "invalid_username"
    assert "123456789" not in str(out)


@pytest.mark.parametrize("edge", ["qzx", "q" + "z" * 31, "qz.-_9"])
def test_username_import_accepts_the_edges(env, admin, edge):
    cid = env.cohort(admin, "username")
    out = env.imp(admin, cid, f"{edge}, Fake Edge")
    assert out["added"] == 1, out
    assert env.login(edge.upper()).status_code == 200


def test_username_import_reports_a_missing_name(env, admin):
    cid = env.cohort(admin, "username")
    out = env.imp(admin, cid, f"{uname()}\n{uname()},   \n{uname()}, Fake Ok")
    assert out["added"] == 1
    assert [r["code"] for r in out["rows"][:2]] == ["missing_name", "missing_name"]
    assert all(r["message"].strip() for r in out["rows"][:2])


def test_username_import_duplicates_in_the_paste_are_by_normalized_name(env, admin):
    cid = env.cohort(admin, "username")
    user = uname()
    out = env.imp(
        admin, cid, f"{user}, Fake First\n{uname()}, Fake Other\n {user.upper()} , Fake Two"
    )
    assert out["added"] == 2
    assert [r["status"] for r in out["rows"]] == ["added", "added", "error"]
    assert out["rows"][2]["code"] == "duplicate_in_paste" and out["rows"][2]["message"].strip()
    assert user not in str(out).lower()
    names = [s["name"] for s in admin.get(f"/api/admin/cohorts/{cid}/students").json()]
    assert "Fake Two" not in names and "Fake First" in names


def test_username_import_reports_one_that_already_exists_in_any_class(env, admin):
    mine = env.cohort(admin, "username")
    other = env.cohort(admin, "username")
    user, _ = env.student(admin, other, name="Fake Elsewhere")
    out = env.imp(admin, mine, f"{user.upper()}, Fake Moved\n{uname()}, Fake New")
    assert out["added"] == 1
    assert out["rows"][0]["code"] == "already_exists" and out["rows"][0]["message"].strip()
    assert user not in str(out).lower()
    assert env.login(user, CLASS_PASSWORD).json()["name"] == "Fake Elsewhere"
    again = env.imp(admin, other, f"{user}, Fake Again")
    assert again["rows"][0]["code"] == "already_exists"


def test_username_import_twice_adds_nothing_the_second_time(env, admin):
    cid = env.cohort(admin, "username")
    text = f"{uname()}, Fake A\n{uname()}, Fake B"
    assert env.imp(admin, cid, text)["added"] == 2
    again = env.imp(admin, cid, text)
    assert again["added"] == 0
    assert [r["code"] for r in again["rows"]] == ["already_exists", "already_exists"]


def test_username_import_hebrew_display_name(env, admin):
    cid = env.cohort(admin, "username")
    user = uname()
    assert env.imp(admin, cid, f"{user}, דנה כהן (בדיקה)")["added"] == 1
    assert env.login(user).json()["name"] == "דנה כהן (בדיקה)"


def test_username_import_needs_an_admin(env, admin):
    cid = env.cohort(admin, "username")
    body = {"text": f"{uname()}, Fake Name"}
    assert env.new_client().post(f"/api/admin/cohorts/{cid}/import", json=body).status_code == 401


# ---------------------------------------------------------------- never stored or shown plain


def test_username_stored_only_as_its_keyed_hash(env, admin):
    cid = env.cohort(admin, "username")
    user = uname("store")
    env.imp(admin, cid, f"{user.upper()} , Fake Stored\n1bad-{user}, Fake Bad")
    rows = env.student_rows(cid)
    assert [r["id_hash"] for r in rows] == [u_hash(user)]
    # no column of the students row holds the username, in any case
    for row in rows:
        for column, value in dict(row).items():
            assert user not in str(value).lower(), f"students.{column} holds the username"
    dump = env.dump_everything().lower()
    assert user not in dump, "a username is stored somewhere"
    assert "1bad-" not in dump
    assert u_hash(user) in dump  # the dump does cover the students table


def test_username_never_stored_plain_after_signin_and_rename(env, admin):
    cid = env.cohort(admin, "username")
    old, name = env.student(admin, cid)
    new = uname("new")
    assert env.login(old).status_code == 200
    key = env.key(admin, cid, name)
    assert (
        admin.post(f"/api/admin/students/{key}/username", json={"username": new}).status_code == 200
    )
    assert env.login(new.upper()).status_code == 200
    dump = env.dump_everything().lower()
    assert old not in dump and new not in dump
    assert u_hash(new) in dump


def test_admin_views_never_show_a_username(env, admin):
    cid = env.cohort(admin, "username")
    user, name = env.student(admin, cid)
    key = env.key(admin, cid, name)
    paths = [
        f"/api/admin/cohorts/{cid}/students",
        f"/api/admin/students/{key}",
        "/api/admin/cohorts",
    ]
    for path in paths:
        resp = admin.get(path)
        assert resp.status_code == 200, (path, resp.text)
        assert user not in resp.text.lower(), path
        assert u_hash(user) not in resp.text, path
    table = admin.get("/api/admin/class", params={"cohort": cid})
    assert table.status_code == 200
    assert user not in table.text.lower() and u_hash(user) not in table.text


# ---------------------------------------------------------------- rename


def _rename(admin, key: str, username):
    return admin.post(f"/api/admin/students/{key}/username", json={"username": username})


def test_rename_moves_progress(env, admin):
    cid = env.cohort(admin, "username")
    old, name = env.student(admin, cid)
    bystander, _ = env.student(admin, cid)
    old_h, new = u_hash(old), uname("new")
    env.progress(old_h)
    env.progress(u_hash(bystander))
    before = env.counts(old_h)
    assert before == {
        "lab_sessions": 2,
        "task_results": 1,
        "lab_runs": 1,
        "lab_completions": 1,
        "students": 1,
    }
    note = "needs a seat near the door"
    key = env.key(admin, cid, name)
    assert admin.patch(f"/api/admin/students/{key}", json={"note": note}).status_code == 200

    resp = _rename(admin, key, f" {new.upper()} ")
    assert resp.status_code == 200, resp.text

    # progress and sessions follow the student to the new username
    assert env.counts(u_hash(new)) == before
    assert env.counts(old_h) == {t: 0 for t in (*TABLES, "students")}
    assert env.counts(u_hash(bystander))["task_results"] == 1  # nobody else moved
    # the same student: class, name, note, one row
    rows = [r for r in env.student_rows(cid) if r["id_hash"] == u_hash(new)]
    assert len(rows) == 1 and rows[0]["name"] == name and rows[0]["note"] == note
    assert len(env.student_rows(cid)) == 2
    # the new username signs in (in any spelling); the old one no longer does
    assert env.login(new).json()["name"] == name
    assert env.login(new.upper() + " ").status_code == 200
    gone = env.login(old)
    assert gone.status_code == 401 and gone.json() == INVALID
    # and the teacher still finds the student at the same key
    assert admin.get(f"/api/admin/students/{key}").status_code == 200


def test_old_username_is_free_after_rename(env, admin):
    cid = env.cohort(admin, "username")
    old, name = env.student(admin, cid)
    key = env.key(admin, cid, name)
    assert _rename(admin, key, uname("new")).status_code == 200
    out = env.imp(admin, cid, f"{old}, Fake Newcomer")
    assert out["added"] == 1
    assert env.login(old).json()["name"] == "Fake Newcomer"


def test_rename_to_a_taken_username_is_409(env, admin):
    mine = env.cohort(admin, "username")
    other = env.cohort(admin, "username", password=OTHER_PASSWORD)
    a, a_name = env.student(admin, mine)
    taken_same_class, _ = env.student(admin, mine)
    taken_other_class, _ = env.student(admin, other)
    a_h = u_hash(a)
    env.progress(a_h)
    key = env.key(admin, mine, a_name)
    for taken in (taken_same_class, taken_other_class.upper(), f" {taken_same_class} "):
        resp = _rename(admin, key, taken)
        assert resp.status_code == 409, resp.text
        assert taken.strip().lower() not in resp.text.lower()
    assert env.counts(a_h)["task_results"] == 1 and env.counts(a_h)["students"] == 1
    assert env.login(a).status_code == 200
    assert env.login(taken_same_class).status_code == 200  # the other student is untouched
    assert env.login(taken_other_class, OTHER_PASSWORD).status_code == 200


@pytest.mark.parametrize("bad", ["1abc", "ab", "q" * 33, "dana k", "", "   ", "דנהכהן", "a@bcd"])
def test_rename_to_an_invalid_username_is_422(env, admin, bad):
    cid = env.cohort(admin, "username")
    old, name = env.student(admin, cid)
    env.progress(u_hash(old))
    key = env.key(admin, cid, name)
    resp = _rename(admin, key, bad)
    assert resp.status_code == 422, resp.text
    assert env.counts(u_hash(old))["task_results"] == 1
    assert env.login(old).status_code == 200


def test_rename_needs_a_username_field(env, admin):
    cid = env.cohort(admin, "username")
    _, name = env.student(admin, cid)
    key = env.key(admin, cid, name)
    assert admin.post(f"/api/admin/students/{key}/username", json={}).status_code == 422
    assert (
        admin.post(f"/api/admin/students/{key}/username", json={"username": 5}).status_code == 422
    )


@pytest.mark.parametrize("key", ["00000000-0000-4000-8000-000000000000", "not-a-key", "5"])
def test_rename_of_an_unknown_student_is_404(env, admin, key):
    assert _rename(admin, key, uname()).status_code == 404


def test_rename_needs_an_admin(env, admin):
    cid = env.cohort(admin, "username")
    old, name = env.student(admin, cid)
    key = env.key(admin, cid, name)
    new = uname("new")
    assert _rename(env.new_client(), key, new).status_code == 401
    student = env.new_client()
    assert (
        student.post("/api/auth/login", json={"id": old, "password": CLASS_PASSWORD}).status_code
        == 200
    )
    assert _rename(student, key, new).status_code == 403
    assert env.login(old).status_code == 200
    assert env.login(new).status_code == 401


def test_rename_of_a_student_of_an_id_class_is_refused(env, admin):
    cid = env.cohort(admin, "id")
    raw = fresh_id()
    env.imp(admin, cid, f"{raw}, Fake Id Student")
    key = env.key(admin, cid, "Fake Id Student")
    resp = _rename(admin, key, uname())
    assert resp.status_code in (409, 422), resp.text
    assert env.login(raw).status_code == 200
    assert [r["id_hash"] for r in env.student_rows(cid)] == [id_hash(raw)]


def test_rename_response_and_listing_carry_no_hash(env, admin):
    cid = env.cohort(admin, "username")
    _, name = env.student(admin, cid)
    key = env.key(admin, cid, name)
    new = uname("new")
    resp = _rename(admin, key, new)
    assert resp.status_code == 200
    assert u_hash(new) not in resp.text
    assert u_hash(new) not in admin.get(f"/api/admin/cohorts/{cid}/students").text


# ---------------------------------------------------------------- rate limiting


def test_rate_limiting_applies_per_username_in_any_spelling(env, admin):
    cid = env.cohort(admin, "username")
    user, _ = env.student(admin, cid)
    other, _ = env.student(admin, cid)
    spellings = [user, user.upper(), f" {user} ", user.title()]
    for i in range(10):  # each from its own address: only the username key can trip
        resp = env.login(spellings[i % 4], "wrong-" + "password")
        assert resp.status_code == 401, (i, resp.text)
    blocked = env.login(user, CLASS_PASSWORD)  # even the right password
    assert blocked.status_code == 429 and blocked.json() == {"detail": "too_many_attempts"}
    assert env.login(user.upper(), CLASS_PASSWORD).status_code == 429
    assert env.login(other, CLASS_PASSWORD).status_code == 200  # somebody else is not blocked


def test_rate_limiting_counts_an_unknown_username_too(env, admin):
    env.cohort(admin, "username")
    ghost = uname("ghost")
    for i in range(10):
        assert env.login(ghost, "wrong-" + "password").status_code == 401, i
    assert env.login(ghost, "wrong-" + "password").status_code == 429


def test_rate_limiting_applies_per_address_to_username_attempts(env, admin):
    cid = env.cohort(admin, "username")
    real, _ = env.student(admin, cid)
    ip = fresh_ip()
    client = env.new_client(ip)
    guesses = [uname("g"), uname("g"), uname("g"), "ab", "dana k", "1abc", "", uname("g"), "x"]
    guesses.append(uname("g"))
    for i, guess in enumerate(guesses):  # ten attempts, valid and invalid shapes alike
        resp = client.post("/api/auth/login", json={"id": guess, "password": CLASS_PASSWORD})
        assert resp.status_code == 401, (i, resp.text)
    blocked = client.post("/api/auth/login", json={"id": real, "password": CLASS_PASSWORD})
    assert blocked.status_code == 429 and blocked.json() == {"detail": "too_many_attempts"}
    assert env.login(real, CLASS_PASSWORD).status_code == 200  # another address is fine


def test_a_good_username_signin_does_not_count_against_the_limit(env, admin):
    cid = env.cohort(admin, "username")
    user, _ = env.student(admin, cid)
    ip = fresh_ip()
    for i in range(15):
        assert env.login(user, CLASS_PASSWORD, ip=ip).status_code == 200, i


# ---------------------------------------------------------------- logs


def test_no_log_line_contains_a_username(env, admin, caplog):
    cid = env.cohort(admin, "username")
    id_cls = env.cohort(admin, "id", password=OTHER_PASSWORD)
    user, name = uname("log"), "Fake Logged"
    bad = [uname("log").replace("qz", "9z", 1), "qzlogbad ", "zq", "dana qzlog"]
    new = uname("log")
    typed = [f"{user.upper()} ", user, new, new.upper(), *bad]
    ghost = uname("log")
    with caplog.at_level(logging.DEBUG):
        paste = f"{user.upper()}, {name}\n" + "\n".join(f"{b}, Fake Bad" for b in bad)
        env.imp(admin, cid, paste)
        env.imp(admin, id_cls, f"{uname('log')}, Fake Wrong Kind")  # a username at an id class
        assert env.login(f"{user.upper()} ").status_code == 200
        assert env.login(user, "wrong-" + "password").status_code == 401
        assert env.login(ghost).status_code == 401
        assert env.login(ghost, OTHER_PASSWORD).status_code == 401
        for b in bad:
            env.login(b)
        for _ in range(12):  # run into the limit
            env.login(user, "wrong-" + "password")
        key = env.key(admin, cid, name)
        assert _rename(admin, key, new).status_code == 200
        assert _rename(admin, key, user).status_code in (200, 409)
        assert _rename(admin, key, "1abc").status_code == 422
        assert env.login(new).status_code in (200, 401, 429)
        admin.get(f"/api/admin/students/{key}")
    logged = "\n".join(
        r.getMessage() + " " + str(r.args) + " " + (str(r.exc_info) if r.exc_info else "")
        for r in caplog.records
    ).lower()
    assert caplog.records, "nothing was logged at all: the capture is not working"
    for secret in (user, new, ghost, *bad, *typed, paste.lower()):
        assert secret.strip().lower() not in logged, f"{secret!r} was logged"
    assert "dana qzlog" not in logged
