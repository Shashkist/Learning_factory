"""Teacher API (D59, slice 1): cohorts and paste import. Every route needs an admin session.

Raw ids and the pasted text live in memory only while a request is handled: ids are hashed,
nothing of the paste is logged or stored, and error messages never repeat an id.
"""
import os
import re
from datetime import date
from typing import Annotated, Any, Literal, NamedTuple

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

from app import auth, db
from app.auth import current_admin, db_guard
from app.content import DEFAULT_COURSE, Course, course_of
from app.smoke import NOT_SMOKE_SQL, is_smoke_cohort

T = db.SCHEMA

router = APIRouter(prefix="/api/admin", dependencies=[Depends(current_admin)])


async def read_body[M: BaseModel](request: Request, model: type[M]) -> M:
    """The JSON body as `model`, read inside the handler so the admin check comes first.

    FastAPI judges a declared body before the router dependencies run, which would answer 422 to
    an anonymous request. The 422 handler keeps only type, location and message.
    """
    ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
    main, _, sub = ctype.partition("/")
    if main != "application" or not (sub == "json" or sub.endswith("+json")):
        raise _body_error("json_invalid", "JSON content type required")
    try:
        data = await request.json()
    except (ValueError, RecursionError):
        raise _body_error("json_invalid", "JSON decode error") from None
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise RequestValidationError(
            [{**e, "loc": ("body", *e["loc"])} for e in exc.errors()]
        ) from None


def _body_error(kind: str, msg: str) -> RequestValidationError:
    return RequestValidationError([{"type": kind, "loc": ("body",), "msg": msg}])


def printable(value: str) -> bool:
    """No control or bidi-format characters (Postgres refuses NUL; the rest garble the tables)."""
    return value.isprintable()


def _name(value: str) -> str:
    value = value.strip()
    if not value or is_smoke_cohort(value) or not printable(value):
        raise ValueError("invalid name")
    return value


def _date(value: Any) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("expected YYYY-MM-DD")
    day = date.fromisoformat(value)
    if day < MIN_DAY:
        raise ValueError("date too early")
    return day


def _password(value: str) -> str:
    if not value.strip():
        raise ValueError("invalid password")
    return value


MAX_NAME = 200
MAX_LINES = 2000
MIN_DAY = date(2020, 1, 1)
Name = Annotated[str, Field(max_length=MAX_NAME), AfterValidator(_name)]
Password = Annotated[str, Field(min_length=1, max_length=1000), AfterValidator(_password)]
Day = Annotated[date, BeforeValidator(_date)]


class NewCohort(BaseModel):
    name: Name
    password: Password
    access_until: Day
    course: Course = DEFAULT_COURSE
    signin: Literal["id", "username"] = "id"


class CohortEdit(BaseModel):
    name: Name | None = None
    password: Password | None = None
    access_until: Day | None = None

    @model_validator(mode="before")
    @classmethod
    def _course_is_fixed(cls, data: Any) -> Any:
        if isinstance(data, dict) and "course" in data:
            raise ValueError("the course of a class cannot be changed")
        if isinstance(data, dict) and "signin" in data:
            raise ValueError("the sign-in kind of a class cannot be changed")
        return data


class ImportBody(BaseModel):
    text: str = Field(max_length=200_000)

    @field_validator("text")
    @classmethod
    def _line_cap(cls, value: str) -> str:
        if sum(1 for raw in value.split("\n") if raw.strip()) > MAX_LINES:
            raise ValueError("too many lines")
        return value


def _cohort(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "access_until": row["access_until"].isoformat(),
        "students": row["students"],
        "course": course_of(row),
        "signin": row["signin"],
    }


_COHORT_SQL = (
    "select c.id, c.name, c.access_until, c.course, c.signin, "
    f"(select count(*) from {T}.students s where s.cohort_id = c.id)::int as students "
    f"from {T}.cohorts c where {NOT_SMOKE_SQL}"
)


async def _one(pool: Any, cohort_id: int) -> Any:
    row = await pool.fetchrow(f"{_COHORT_SQL} and c.id = $1", cohort_id)
    if row is None:
        raise HTTPException(404, "unknown_cohort")
    return row


@router.get("/cohorts")
async def list_cohorts(request: Request) -> list[dict[str, Any]]:
    with db_guard():
        rows = await auth._pool(request).fetch(f"{_COHORT_SQL} order by c.id")
    return [_cohort(r) for r in rows]


@router.post("/cohorts", status_code=201)
async def create_cohort(request: Request) -> dict[str, Any]:
    body = await read_body(request, NewCohort)
    pool = auth._pool(request)
    pw_hash = await auth.hash_password_bounded(body.password)
    with db_guard():
        cid = await pool.fetchval(
            f"insert into {T}.cohorts (name, password_hash, access_until, course, signin) "
            "values ($1, $2, $3, $4, $5) returning id",
            body.name, pw_hash, body.access_until, body.course, body.signin,
        )
        return _cohort(await _one(pool, cid))


@router.patch("/cohorts/{cohort_id}")
async def edit_cohort(cohort_id: int, request: Request) -> dict[str, Any]:
    body = await read_body(request, CohortEdit)
    pool = auth._pool(request)
    with db_guard():
        await _one(pool, cohort_id)  # before any argon2 work
    fields: dict[str, Any] = {}
    if body.name is not None:
        fields["name"] = body.name
    if body.access_until is not None:
        fields["access_until"] = body.access_until
    if body.password is not None:
        fields["password_hash"] = await auth.hash_password_bounded(body.password)
    with db_guard():
        if fields:  # column names come from the fixed keys above, never from the request
            sets = ", ".join(f"{k} = ${i}" for i, k in enumerate(fields, 2))
            await pool.execute(
                f"update {T}.cohorts set {sets} where id = $1", cohort_id, *fields.values()
            )
        return _cohort(await _one(pool, cohort_id))


class Line(NamedTuple):
    line: int
    id: str  # as pasted: only ever hashed
    name: str


def split_lines(text: str) -> list[Line]:
    """The non-blank lines "ID, name" with their 1-based line numbers; split at the first comma,
    or at the first tab when one comes before any comma (a spreadsheet paste: `ID<TAB>Cohen, Dana`).
    Tabs left in the name (more columns: `ID<TAB>First<TAB>Last`) become single spaces."""
    out = []
    for n, raw in enumerate(text.split("\n"), 1):
        if raw.strip():
            sid, _, name = raw.partition("\t" if "\t" in raw.split(",", 1)[0] else ",")
            out.append(Line(n, sid, re.sub(r"\t+", " ", name).strip()))
    return out


def _error(line: int, code: str, message: str) -> dict[str, Any]:
    # The UI shows the line number itself; the message never repeats the id.
    return {"line": line, "status": "error", "code": code, "message": message}


def check_lines(lines: list[Line], signin: str = "id") -> dict[int, dict[str, Any]]:
    """Per-line errors found without the database (invalid id or username, missing name,
    duplicate). `signin` is the kind of the class: the first column is an ID or a username."""
    by_name = signin == "username"
    valid = auth.valid_username if by_name else auth.valid_id
    norm = auth.normalize_username if by_name else auth.normalize
    errors: dict[int, dict[str, Any]] = {}
    seen: set[str] = set()
    for ln in lines:
        if not valid(ln.id):
            errors[ln.line] = (
                _error(ln.line, "invalid_username", "the username is not valid.")
                if by_name
                else _error(ln.line, "invalid_id", "the ID is not valid.")
            )
        elif not ln.name:
            errors[ln.line] = _error(ln.line, "missing_name", "the name is missing.")
        elif len(ln.name) > MAX_NAME or not printable(ln.name):
            errors[ln.line] = _error(
                ln.line, "invalid_name", "the name is too long or has control characters."
            )
        elif norm(ln.id) in seen:
            errors[ln.line] = _error(
                ln.line,
                "duplicate_in_paste",
                "same username as an earlier line." if by_name else "same ID as an earlier line.",
            )
        else:
            seen.add(norm(ln.id))
    return errors


@router.post("/cohorts/{cohort_id}/import")
async def import_students(cohort_id: int, request: Request) -> dict[str, Any]:
    body = await read_body(request, ImportBody)
    pool = auth._pool(request)
    secret = os.environ.get("LF_ID_SECRET")
    if not secret:
        raise HTTPException(503, "login not configured")
    lines = split_lines(body.text)
    with db_guard():
        by_name = (await _one(pool, cohort_id))["signin"] == "username"
    hasher = auth.username_hash if by_name else auth.id_hash
    errors = check_lines(lines, "username" if by_name else "id")
    good = [(hasher(ln.id, secret), ln) for ln in lines if ln.line not in errors]
    result: dict[int, dict[str, Any]] = dict(errors)
    taken = "this username is already a student." if by_name else "this ID is already a student."
    with db_guard():
        async with pool.acquire() as conn, conn.transaction():
            # In id_hash order: overlapping imports lock rows in the same order (no deadlock).
            for h, ln in sorted(good, key=lambda g: g[0]):
                saved = await conn.fetchval(
                    f"insert into {T}.students (id_hash, name, cohort_id) values ($1, $2, $3) "
                    "on conflict (id_hash) do nothing returning 1",
                    h, ln.name, cohort_id,
                )
                result[ln.line] = (
                    {"line": ln.line, "status": "added"} if saved
                    else _error(ln.line, "already_exists", taken)
                )
    rows = [result[ln.line] for ln in lines]
    return {"added": sum(r["status"] == "added" for r in rows), "rows": rows}


@router.get("/cohorts/{cohort_id}/students")
async def list_students(cohort_id: int, request: Request) -> list[dict[str, Any]]:
    pool = auth._pool(request)
    with db_guard():
        await _one(pool, cohort_id)
        rows = await pool.fetch(
            f"select key, name, note, disabled, access_until from {T}.students "
            "where cohort_id = $1 order by name",
            cohort_id,
        )
    return [
        {
            "key": str(r["key"]),
            "name": r["name"],
            "note": r["note"],
            "disabled": r["disabled"],
            "access_until": r["access_until"].isoformat() if r["access_until"] else None,
        }
        for r in rows
    ]
