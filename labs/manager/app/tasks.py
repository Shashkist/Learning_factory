"""Task engine, slice 1 (D37): the task list, showing a task (setup, shown_at) and navigation.

Showing a hands-on task runs its `setup.sh` as root in the session's container (D45) before
anything is recorded; Next/Skip/Previous/Restart all show a target the same way and never reset
the machine (spec section 5). Check results, attempts and quiz grading are #88; completion is #89.
Nothing sent to a student carries check/setup/solution text or a quiz `correct` field."""
import asyncio
import logging
import math
import os
import re
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StrictInt

from app import db
from app.auth import Principal, current_student, db_guard
from app.content import LANGS, Lab, Task, parse_check_output
from app.flags import fast_lab_detail, fast_lab_reason, fast_task_detail, fast_task_reason
from app.runtime import KILL_BOUND_S, container_name
from app.smoke import NOT_SMOKE_SQL
from app.term_proxy import authorize

log = logging.getLogger("lab-manager")
T = db.SCHEMA
# Worst case of one task show must stay below nginx's proxy_read_timeout (60 s):
# SLOT_WAIT_S + SETUP_TIMEOUT_MAX_S + runtime.KILL_BOUND_S + DB_STEP_BOUND_S
SETUP_TIMEOUT_MAX_S = 40.0
DEFAULT_SETUP_TIMEOUT_S = 40.0
DB_STEP_BOUND_S = 8.0  # the database step after the setup, pool acquire included
DB_SERVER_BOUND_S = 5.0  # lock_timeout and statement_timeout inside that step: the clean path
CHECK_TIMEOUT_S = 20.0  # spec section 7
SLOT_WAIT_S = 5.0  # waiting for an exec slot, on top of the setup timeout


def _max_execs() -> int:
    try:
        return max(1, int(os.environ.get("LF_MAX_EXECS", "")))
    except ValueError:
        return 8


_EXECS = asyncio.Semaphore(_max_execs())
_LOCKS: dict[uuid.UUID, asyncio.Lock] = {}  # one manager process (D23): setups per session
_HOLDERS: dict[uuid.UUID, str] = {}  # the busy slug of the request holding a session's lock

router = APIRouter(prefix="/api/sessions/{session}/tasks")


def setup_timeout() -> float:
    try:
        value = float(os.environ.get("LF_SETUP_TIMEOUT_S", ""))
    except ValueError:
        return DEFAULT_SETUP_TIMEOUT_S
    if not value > 0:  # also nan
        return DEFAULT_SETUP_TIMEOUT_S
    return min(value, SETUP_TIMEOUT_MAX_S)


def _read(lab: Lab, task: Task, name: str) -> str:
    return (lab.path / "tasks" / task.id / name).read_text(encoding="utf-8")


def _title(lab: Lab, task: Task) -> dict[str, str]:
    if task.kind == "quiz":
        return dict(task.question)
    out: dict[str, str] = {}
    for lang in LANGS:
        m = re.search(r"^#+[ \t]*(.+?)[ \t]*$", _read(lab, task, f"task.{lang}.md"), re.M)
        out[lang] = m.group(1) if m else task.id
    return out


def _state(row: Any) -> str:
    if row is None or row["shown_at"] is None:
        return "not_started"
    return "passed" if row["passed_at"] is not None else "shown"


def _detail(lab: Lab, task: Task, row: Any) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": task.id,
        "index": lab.tasks.index(task) + 1,
        "total": len(lab.tasks),
        "kind": task.kind,
        "title": _title(lab, task),
        "state": _state(row),
    }
    if task.kind == "quiz":
        out["question"] = dict(task.question)
        out["options"] = [dict(o) for o in task.options]
    else:
        out["text"] = {lang: _read(lab, task, f"task.{lang}.md") for lang in LANGS}
        out["checklist"] = [dict(i) for i in task.checklist]
    out["solution_available"] = (
        task.kind == "hands-on" and row is not None and int(row["attempts"] or 0) > 0
    )
    return out


class _Ctx:
    def __init__(self, request: Request, sid: uuid.UUID, student: str, lab: Lab, current: Any):
        self.request, self.sid, self.student, self.lab = request, sid, student, lab
        self._bare_started = time.monotonic()  # a bare request (tests, callers) has no state
        self.current: str | None = current
        self.pool = request.app.state.pool

    def task(self, task_id: str | None) -> Task | None:
        return next((t for t in self.lab.tasks if t.id == task_id), None)

    @property
    def started(self) -> float:
        """The request start: `_start` copies the middleware's; else the request clock."""
        state = getattr(self.request, "state", None)
        return getattr(state, "started", None) or db.request_started() or self._bare_started


async def _start(request: Request) -> None:
    """Resolved before the auth dependencies: takes the middleware's request start and stamps
    its own only when no middleware ran (bare test apps).

    A coroutine, so it runs on the event loop at once; a sync dependency would first wait for a
    free thread-pool worker and that wait would not count against the deadline."""
    request.state.started = db.request_started() or time.monotonic()  # the middleware start


async def _ctx(
    session: str,
    request: Request,
    _s: Annotated[None, Depends(_start)],
    p: Annotated[Principal, Depends(current_student)],
) -> _Ctx:
    row = await authorize(request, session, p)
    sid = uuid.UUID(session)
    if row["status"] == "starting":
        raise HTTPException(409, "session_starting")
    if row["status"] != "running":
        raise HTTPException(410, "session_ended")
    lab = request.app.state.labs.get(row["lab_id"])
    if lab is None:
        raise HTTPException(404, "unknown_lab")
    return _Ctx(request, sid, p.subject, lab, row["current_task"])


@asynccontextmanager
async def _session_lock(sid: uuid.UUID, busy: str) -> AsyncIterator[None]:
    """The per-session lock, never waited for: if it is held the caller gets 409 `busy`."""
    lock = _LOCKS.setdefault(sid, asyncio.Lock())
    if lock.locked():  # a holder that is a check is `session_busy` whoever asks
        raise HTTPException(409, "session_busy" if _HOLDERS.get(sid) == "session_busy" else busy)
    try:
        async with lock:
            _HOLDERS[sid] = busy
            try:
                yield
            finally:
                _HOLDERS.pop(sid, None)
    finally:
        if not lock.locked() and _LOCKS.get(sid) is lock:
            del _LOCKS[sid]


async def _show(
    ctx: _Ctx, task: Task, moving_from: str | None = None, repeat_ok: bool = False
) -> dict[str, Any]:
    """Serialised per session: a second show while one runs gets 409 and runs nothing.

    `moving_from` (navigation): the current task the target was computed from; if another
    request changed it before this one got the lock, answer 409 and run nothing. `repeat_ok`:
    if the current task already is the target the move was applied (a retry): answer only."""
    async with _session_lock(ctx.sid, "setup_running"):
        if moving_from is not None:
            now = await _bounded(
                ctx,
                lambda conn: conn.fetchval(
                    f"select current_task from {T}.lab_sessions where id = $1", ctx.sid
                ),
            )
            if now != moving_from:
                if repeat_ok and now == task.id:
                    return _detail(ctx.lab, task, await _result(ctx, task))
                raise HTTPException(409, "task_changed")
        return await _do_show(ctx, task)


@asynccontextmanager
async def _step(ctx: _Ctx, bound: float) -> AsyncIterator[Any]:
    """One database transaction hard-bounded by `bound` (at most DB_STEP_BOUND_S): acquire, the
    body, COMMIT. On any failure the connection is terminated (the server rolls back) instead of
    awaiting a ROLLBACK. The release has its own deadline from the same step and its failure
    never turns a committed change into an error."""
    conn = None
    deadline = time.monotonic() + bound
    try:
        async with asyncio.timeout(bound):
            conn = await ctx.pool.acquire(timeout=min(bound, db.POOL_ACQUIRE_TIMEOUT))
            tx = conn.transaction()
            await tx.start()
            ms = max(1, int(min(DB_SERVER_BOUND_S, bound) * 1000))
            await conn.execute(f"set local lock_timeout = '{ms}ms'")
            await conn.execute(f"set local statement_timeout = '{ms}ms'")
            yield conn
            await tx.commit()
    except BaseException:
        if conn is not None:
            conn.terminate()
        raise
    finally:
        if conn is not None:
            try:
                left = max(0.1, deadline - time.monotonic())
                await ctx.pool.release(conn, timeout=min(bound, left))
            except Exception as exc:  # the pool drops a connection it cannot reset
                log.error("releasing a connection failed (%s)", type(exc).__name__)


async def _record_shown(ctx: _Ctx, task: Task, bound: float = DB_STEP_BOUND_S) -> Any:
    """The database step after the setup: shown_at (first time only) and the current task."""
    async with _step(ctx, bound) as conn:
        row = await conn.fetchrow(
            f"insert into {T}.task_results (student, lab_id, session_id, task_id, shown_at) "
            "values ($1, $2, $3, $4, now()) on conflict (session_id, task_id) "
            "do update set shown_at = coalesce(task_results.shown_at, now()) "
            "returning shown_at, passed_at, attempts",
            ctx.student,
            ctx.lab.id,
            ctx.sid,
            task.id,
        )
        await conn.execute(
            f"update {T}.lab_sessions set current_task = $2 where id = $1", ctx.sid, task.id
        )
    return row


def _left(ctx: _Ctx) -> float:
    """Seconds of the request budget still unspent."""
    left = db.time_left(getattr(ctx, "started", None))  # the one request clock
    return db.REQUEST_DEADLINE_S if left is None else left


def _step_bound(ctx: _Ctx, code: str = "setup_timeout") -> float:
    """The bound of one database step; no time left is a JSON 504 (`code`: show or check)."""
    left = _left(ctx)
    if left <= 0:
        raise _timeout_error(code=code)
    return min(DB_STEP_BOUND_S, left)


async def _bounded(
    ctx: _Ctx, call: Callable[[Any], Awaitable[Any]], code: str = "setup_timeout"
) -> Any:
    """A single database read through the bounded step: bounded acquire, terminate on a timed-out
    read, bounded release."""
    bound = _step_bound(ctx, code)
    with db_guard():  # a TimeoutError here is answered 503 by db_guard
        async with _step(ctx, bound) as conn:
            return await call(conn)


async def _result(ctx: _Ctx, task: Task, code: str = "setup_timeout") -> Any:
    return await _bounded(
        ctx,
        lambda conn: conn.fetchrow(
            f"select shown_at, passed_at, attempts from {T}.task_results "
            "where session_id = $1 and task_id = $2",
            ctx.sid,
            task.id,
        ),
        code,
    )


def _timeout_error(
    message: str = "The server is busy; try again.", code: str = "setup_timeout"
) -> HTTPException:
    return HTTPException(504, {"code": code, "message": message})


async def _do_show(ctx: _Ctx, task: Task) -> dict[str, Any]:
    """Run the setup (hands-on), then record shown_at (first time only) and the current task."""
    left = _left(ctx)
    if left <= 0:
        log.error("show of %s in session %s had no time left", task.id, ctx.sid)
        raise _timeout_error()
    if task.kind == "hands-on":
        script = (ctx.lab.path / "tasks" / task.id / "setup.sh").read_bytes().decode("utf-8")
        try:
            await asyncio.wait_for(_EXECS.acquire(), min(SLOT_WAIT_S, left))
        except TimeoutError:
            log.error("setup of %s in session %s found no free exec slot", task.id, ctx.sid)
            raise _timeout_error() from None
        left = _left(ctx)
        budget = min(setup_timeout(), left - KILL_BOUND_S - DB_STEP_BOUND_S)
        if budget <= 0:
            _EXECS.release()
            log.error("setup of %s in session %s had no time left", task.id, ctx.sid)
            raise _timeout_error()
        try:
            res = await ctx.request.app.state.runtime.exec_script(
                container_name(ctx.sid), script, budget
            )
        except Exception as exc:
            log.error("setup of %s in session %s failed (%s)", task.id, ctx.sid, type(exc).__name__)
            raise HTTPException(
                502, {"code": "setup_failed", "message": "The task could not be set up."}
            ) from None
        finally:
            _EXECS.release()
        if res.timed_out:
            log.error("setup of %s in session %s timed out", task.id, ctx.sid)
            raise _timeout_error("Setting up the task took too long.")
        if res.exit_code != 0:
            log.error("setup of %s in session %s exited %s", task.id, ctx.sid, res.exit_code)
            raise HTTPException(
                502, {"code": "setup_failed", "message": "The task could not be set up."}
            )
        left = _left(ctx)
    bound = min(DB_STEP_BOUND_S, left)
    if bound <= 0:
        raise _timeout_error()
    with db_guard():  # a TimeoutError here is answered 503 by db_guard
        row = await _record_shown(ctx, task, bound)
    ctx.current = task.id
    return _detail(ctx.lab, task, row)


@router.get("")
async def task_list(ctx: Annotated[_Ctx, Depends(_ctx)]) -> dict[str, Any]:
    rows = await _bounded(
        ctx,
        lambda conn: conn.fetch(
            f"select task_id, shown_at, passed_at from {T}.task_results where session_id = $1",
            ctx.sid,
        ),
    )
    by_id = {r["task_id"]: r for r in rows}
    return {
        "lab_id": ctx.lab.id,
        "current": ctx.current if ctx.task(ctx.current) else None,
        "tasks": [
            {
                "id": t.id,
                "index": i,
                "kind": t.kind,
                "title": _title(ctx.lab, t),
                "state": _state(by_id.get(t.id)),
                "has_hint": t.has_hint,
            }
            for i, t in enumerate(ctx.lab.tasks, 1)
        ],
    }


def _current(ctx: _Ctx) -> Task:
    task = ctx.task(ctx.current)
    if task is None:
        raise HTTPException(409, "no_current_task")
    return task


@router.get("/current")
async def current_task(ctx: Annotated[_Ctx, Depends(_ctx)]) -> dict[str, Any]:
    task = ctx.task(ctx.current)
    if task is None:
        raise HTTPException(404, "no_current_task")
    return _detail(ctx.lab, task, await _result(ctx, task))


class _Move(BaseModel):
    """Optional body of Next/Skip/Previous: the task the student moves from (#222)."""

    from_: str | None = Field(None, alias="from")


@router.post("/current/{action}")
async def navigate(
    action: str, ctx: Annotated[_Ctx, Depends(_ctx)], body: _Move | None = None
) -> dict[str, Any]:
    offsets = {"next": 1, "skip": 1, "previous": -1, "restart": 0}
    if action not in offsets:
        raise HTTPException(404, "unknown_action")
    here = ctx.lab.tasks.index(_current(ctx))
    frm = body.from_ if body is not None and offsets[action] != 0 else None
    if frm is not None and frm != ctx.lab.tasks[here].id:
        src = ctx.task(frm)
        after = ctx.lab.tasks.index(src) + offsets[action] if src is not None else -1
        if after != here:
            raise HTTPException(409, "task_changed")
        # the move was already applied (a retry): the lock decides, the answer is the current task
        return await _show(ctx, ctx.lab.tasks[here], moving_from=frm, repeat_ok=True)
    target = here + offsets[action]
    if target >= len(ctx.lab.tasks):
        raise HTTPException(409, "no_next_task")
    if target < 0:
        raise HTTPException(409, "no_previous_task")
    return await _show(
        ctx, ctx.lab.tasks[target], moving_from=ctx.lab.tasks[here].id, repeat_ok=frm is not None
    )


@router.post("/{task_id}/show")
async def show_task(task_id: str, ctx: Annotated[_Ctx, Depends(_ctx)]) -> dict[str, Any]:
    task = ctx.task(task_id)
    if task is None:
        raise HTTPException(404, "unknown_task")
    return await _show(ctx, task)


async def _complete(conn: Any, ctx: _Ctx) -> None:
    """If every task of the lab has passed in this session, record the completion (once) and
    the session's lab run. Runs in the transaction of the passing task."""
    done = await conn.fetchval(
        f"select count(*) from {T}.task_results "
        "where session_id = $1 and passed_at is not null and task_id = any($2)",
        ctx.sid,
        [t.id for t in ctx.lab.tasks],
    )
    if done != len(ctx.lab.tasks):
        return
    first = (
        await conn.fetchval(
            f"insert into {T}.lab_completions (student, lab_id) values ($1, $2) "
            "on conflict do nothing returning 1",
            ctx.student,
            ctx.lab.id,
        )
        is not None
    )
    active = math.ceil(  # whole seconds, once: the flag, its texts and the stored row agree
        await conn.fetchval(f"select active_seconds from {T}.lab_sessions where id = $1", ctx.sid)
    )
    priors: list[int] = []
    if first:
        rows = await conn.fetch(  # runs without heartbeat data (0 s) say nothing about the class
            f"select r.active_seconds from {T}.lab_runs r "
            f"join {T}.students s on s.id_hash = r.student "
            f"join {T}.cohorts c on c.id = s.cohort_id "
            f"where {NOT_SMOKE_SQL} and r.lab_id = $1 and r.first_completion "
            "and r.student <> $2 and r.active_seconds > 0",
            ctx.lab.id,
            ctx.student,
        )
        priors = [r["active_seconds"] for r in rows]
    reason = fast_lab_reason(active, ctx.lab.fast_lab_min, priors, repeat=not first)
    detail = fast_lab_detail(active, ctx.lab.fast_lab_min, priors, repeat=not first) or {}
    fast = reason is not None
    await conn.execute(
        f"insert into {T}.lab_runs (student, lab_id, session_id, first_completion, "
        "active_seconds, fast_flag, fast_reason, fast_code, fast_seconds, fast_threshold) "
        "values ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10) "
        "on conflict (session_id) do nothing",
        ctx.student,
        ctx.lab.id,
        ctx.sid,
        first,
        active,
        fast,
        reason,
        detail.get("code"),
        detail.get("seconds"),
        detail.get("threshold"),
    )


async def _count_attempt(ctx: _Ctx, task: Task, passed: bool) -> int:
    """One atomic increment; `passed_at` only on the first pass, never cleared. The first pass
    also sets the task's fast flag and may complete the lab, in the same transaction."""
    attempts = None
    bound = _step_bound(ctx, "check_timeout")
    with db_guard():  # a TimeoutError here is answered 503 by db_guard
        async with _step(ctx, bound) as conn:
            # lock order: task row, then session row (as in _do_show). The session lock
            # serialises completions per session (two tasks passing at once each see the
            # other's commit) and keeps End-lab from slipping in between.
            old = await conn.fetchrow(
                f"select passed_at, extract(epoch from now() - shown_at) as secs "
                f"from {T}.task_results where session_id = $1 and task_id = $2 "
                "and shown_at is not null for update",
                ctx.sid,
                task.id,
            )
            if old is not None and await conn.fetchval(
                f"select 1 from {T}.lab_sessions where id = $1 and status = 'running' "
                "for no key update",
                ctx.sid,
            ) is None:
                old = None
            attempts = None
            if old is not None:
                first_pass = passed and old["passed_at"] is None
                fast, reason, detail = False, None, {}
                if first_pass:
                    repeat = await conn.fetchval(
                        f"select exists (select 1 from {T}.lab_completions "
                        "where student = $1 and lab_id = $2)",
                        ctx.student,
                        ctx.lab.id,
                    )
                    secs = float(old["secs"])
                    reason = fast_task_reason(
                        task.id, task.kind, secs, task.min_task_seconds, repeat
                    )
                    fast = reason is not None
                    detail = (
                        fast_task_detail(
                            task.id, task.kind, secs, task.min_task_seconds, repeat
                        )
                        or {}
                    )
                attempts = await conn.fetchval(
                    f"update {T}.task_results set attempts = attempts + 1, "
                    "passed_at = case when $3 then now() else passed_at end, "
                    "fast_flag = case when $3 then $4 else fast_flag end, "
                    "fast_reason = case when $3 then $5 else fast_reason end, "
                    "fast_code = case when $3 then $6 else fast_code end, "
                    "fast_seconds = case when $3 then $7 else fast_seconds end, "
                    "fast_threshold = case when $3 then $8 else fast_threshold end "
                    "where session_id = $1 and task_id = $2 returning attempts",
                    ctx.sid,
                    task.id,
                    first_pass,
                    fast,
                    reason,
                    detail.get("code"),
                    detail.get("seconds"),
                    detail.get("threshold"),
                )
                if first_pass:
                    await _complete(conn, ctx)
    if attempts is None:
        status = await _bounded(
            ctx,
            lambda conn: conn.fetchval(
                f"select status from {T}.lab_sessions where id = $1", ctx.sid
            ),
            "check_timeout",
        )
        if status != "running":
            raise HTTPException(410, "session_ended")
        raise HTTPException(409, "task_not_shown")
    return int(attempts)


async def _gradable(ctx: _Ctx, task_id: str, kind: str) -> Task:
    task = ctx.task(task_id)
    if task is None:
        raise HTTPException(404, "unknown_task")
    if task.kind != kind:
        raise HTTPException(409, "wrong_task_kind")
    row = await _result(ctx, task, "check_timeout")
    if row is None or row["shown_at"] is None:
        raise HTTPException(409, "task_not_shown")
    return task


async def _run_check(ctx: _Ctx, task: Task) -> tuple[str | None, str, bool]:
    """(reason, output, exited 0); the reason is "timeout" or "error" when nothing was read."""
    script = (ctx.lab.path / "tasks" / task.id / "check.sh").read_bytes().decode("utf-8")
    try:
        await asyncio.wait_for(_EXECS.acquire(), max(0.0, min(SLOT_WAIT_S, _left(ctx))))
    except TimeoutError:
        log.error("check of %s in session %s found no free exec slot", task.id, ctx.sid)
        return "error", "", False
    budget = min(ctx.lab.check_timeout_s, _left(ctx) - KILL_BOUND_S - DB_STEP_BOUND_S)
    if budget <= 0:
        _EXECS.release()
        log.error("check of %s in session %s had no time left", task.id, ctx.sid)
        return "error", "", False
    try:
        res = await ctx.request.app.state.runtime.exec_script(
            container_name(ctx.sid), script, budget
        )
    except Exception as exc:
        log.error("check of %s in session %s failed (%s)", task.id, ctx.sid, type(exc).__name__)
        return "error", "", False
    finally:
        _EXECS.release()
    if res.timed_out:
        log.error("check of %s in session %s timed out", task.id, ctx.sid)
        return "timeout", "", False
    return None, res.output, res.exit_code == 0


@router.post("/{task_id}/check")
async def check_task(task_id: str, ctx: Annotated[_Ctx, Depends(_ctx)]) -> dict[str, Any]:
    task = await _gradable(ctx, task_id, "hands-on")
    async with _session_lock(ctx.sid, "session_busy"):
        reason, output, exit_ok = await _run_check(ctx, task)
        res = parse_check_output(output, 0 if exit_ok else 1, len(task.checklist))
        items = [
            {
                "n": n,
                "text": dict(text),
                "passed": n in res.items and res.items[n].passed,
                "hint": res.items[n].hint if n in res.items else None,
            }
            for n, text in enumerate(task.checklist, 1)
        ]
        passed = res.passed
        if reason == "error":  # the server's failure, not the student's: no attempt
            attempts = await _bounded(
                ctx,
                lambda conn: conn.fetchval(
                    f"select attempts from {T}.task_results where session_id = $1 and task_id = $2",
                    ctx.sid,
                    task.id,
                ),
                "check_timeout",
            )
            attempts = int(attempts or 0)
        else:
            attempts = await _count_attempt(ctx, task, passed)
    return {"passed": passed, "attempts": attempts, "reason": reason, "checklist": items}


class _Answer(BaseModel):
    option: StrictInt


@router.post("/{task_id}/answer")
async def answer_task(
    task_id: str, body: _Answer, ctx: Annotated[_Ctx, Depends(_ctx)]
) -> dict[str, Any]:
    task = await _gradable(ctx, task_id, "quiz")
    if not 0 <= body.option < len(task.options):
        raise HTTPException(422, "invalid_option")
    correct = body.option == task.correct
    return {"correct": correct, "attempts": await _count_attempt(ctx, task, correct)}


@router.post("/{task_id}/solution")
async def solution(
    task_id: str, response: Response, ctx: Annotated[_Ctx, Depends(_ctx)]
) -> dict[str, Any]:
    """The solution text, after the first graded attempt of this task; records the first view."""
    task = ctx.task(task_id)
    if task is None:
        raise HTTPException(404, "unknown_task")
    if task.kind != "hands-on":
        raise HTTPException(404, "no_solution")
    en = _read(ctx.lab, task, "solution.en.md")
    he = _read(ctx.lab, task, "solution.he.md")
    stamped = await _bounded(
        ctx,
        lambda conn: conn.fetchval(
            f"update {T}.task_results set solution_viewed_at = coalesce(solution_viewed_at, now()) "
            "where session_id = $1 and task_id = $2 and attempts > 0 returning 1",
            ctx.sid,
            task.id,
        ),
    )
    if stamped is None:
        raise HTTPException(403, "solution_locked")
    response.headers["Cache-Control"] = "no-store"
    return {"solution": {"en": en, "he": he}}


@router.post("/{task_id}/hint")
async def hint(
    task_id: str, response: Response, ctx: Annotated[_Ctx, Depends(_ctx)]
) -> dict[str, Any]:
    """The hint text; records the first view only. Unlike the solution it needs no attempt, and
    a task never shown gets a result row without `shown_at`, so the view is kept and nothing
    else changes (the task stays not started)."""
    task = ctx.task(task_id)
    if task is None:
        raise HTTPException(404, "unknown_task")
    if not task.has_hint:
        raise HTTPException(404, "no_hint")
    en = _read(ctx.lab, task, "hint.en.md")
    he = _read(ctx.lab, task, "hint.he.md")
    await _bounded(
        ctx,
        lambda conn: conn.execute(
            f"insert into {T}.task_results (student, lab_id, session_id, task_id, hint_viewed_at) "
            "values ($1, $2, $3, $4, now()) on conflict (session_id, task_id) do update "
            "set hint_viewed_at = coalesce(task_results.hint_viewed_at, now())",
            ctx.student,
            ctx.lab.id,
            ctx.sid,
            task.id,
        ),
    )
    response.headers["Cache-Control"] = "no-store"
    return {"hint": {"en": en, "he": he}}


theory_router = APIRouter(prefix="/api/sessions/{session}")


@theory_router.get("/theory")
async def theory(response: Response, ctx: Annotated[_Ctx, Depends(_ctx)]) -> dict[str, Any]:
    """The lab's theory text, in both languages, at once (no task shown, no attempt)."""
    if not ctx.lab.has_theory:
        raise HTTPException(404, "no_theory")
    response.headers["Cache-Control"] = "no-store"
    return {
        "theory": {
            lang: (ctx.lab.path / f"theory.{lang}.md").read_text(encoding="utf-8")
            for lang in LANGS
        }
    }
