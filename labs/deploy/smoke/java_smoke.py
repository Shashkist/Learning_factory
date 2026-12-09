"""Live Java smoke client (issue #839, decisions D251, D54, D36).

Runs right after tasks.py with the same environment. Logs in as the synthetic smoke student, starts
the internal lab `java-smoke` and drives its one hands-on task through the public URL: terminal,
show, check (fails: the file is missing), write the answer in the terminal, check (passes), end.
Prints one `ok <step>` line per step (the first is `ok start <session id>`).

    SMOKE_ID=... SMOKE_PASSWORD=... [SMOKE_TIMEOUT=60] python java_smoke.py [BASE_URL]

On failure exits 1 with `smoke failed: <step>: <reason>` on stderr; the session is always ended.
Never prints the password, the cookie, the student id or a traceback.
"""
import json
import os
import sys

from lab_api import STOP_STEP, Fail, leave, login, run_then_end, start
from tasks import (
    CHECK_KEYS,
    DEFAULT_BASE,
    StepFail,
    _contract,
    _ok,
    _post,
    _prompt,
    _type,
    _wait,
)
from terminal import _open

LAB_ID = "java-smoke"
TASK = "01-print-four"
MARK = "java-ok"  # typed first on the line, so a wrapped echo cannot split it
ANSWER = (
    f": {MARK}; mkdir -p ~/hello; printf '%s' "
    "'public class Main { public static void main(String[] a) { System.out.println(4); } }' "
    "> ~/hello/Main.java"
)


def _fix_done(buf: str) -> bool:
    """The typed command was echoed and a prompt came after that echo."""
    i = buf.find(MARK)
    return i >= 0 and _prompt(buf[i:])


async def _steps(base: str, sid: str, cookie: str, timeout: float) -> None:
    url = ("wss" if base.startswith("https") else "ws") + base[base.index("://") :]
    task = f"/api/sessions/{sid}/tasks/{TASK}"
    try:
        ws = await _open(f"{url}/s/{sid}/term/ws", cookie, timeout, base)
    except Exception as exc:  # noqa: BLE001
        raise StepFail("terminal", f"terminal websocket failed ({type(exc).__name__})") from None
    async with ws:
        await ws.send(json.dumps({"AuthToken": "", "columns": 80, "rows": 24}).encode())
        await _wait(ws, _prompt, timeout, "terminal", "no shell prompt in the terminal")
        _ok("terminal")

        await _post("show", base, f"{task}/show", cookie)
        _ok("show")

        res = await _post("check-fail", base, f"{task}/check", cookie)
        _contract("check-fail", res, CHECK_KEYS)
        items = res.get("checklist")
        if res.get("passed") is not False:
            raise StepFail("check-fail", "the check passed before the change")
        if (
            not isinstance(items, list) or not items or not isinstance(items[0], dict)
            or items[0].get("passed") is not False
            or "missing" not in str(items[0].get("hint"))
        ):
            raise StepFail("check-fail", "expected item 1 failed with a hint saying missing")
        _ok("check-fail")

        await _type(ws, ANSWER)
        await _wait(ws, _fix_done, timeout, "fix", "no shell prompt after the change")
        _ok("fix")

        res = await _post("check-pass", base, f"{task}/check", cookie)
        _contract("check-pass", res, CHECK_KEYS)
        if res.get("passed") is not True:
            raise StepFail("check-pass", "the check still fails after the change")
        _ok("check-pass")


def run(base: str, student: str, password: str, timeout: float) -> tuple[str, str] | None:
    """Run the smoke; return (step, reason) of the failure, or None."""
    try:
        return _run(base, student, password, timeout)
    except StepFail as exc:
        return exc.step, str(exc)


def _run(base: str, student: str, password: str, timeout: float) -> tuple[str, str] | None:
    try:
        cookie = login(base, student, password)
    except Fail as exc:
        raise StepFail("login", str(exc)) from None
    try:
        sid = start(base, cookie, LAB_ID)
    except Fail as exc:
        raise StepFail("start", str(exc)) from None
    print(f"ok start {sid}", flush=True)  # the workflow reads the session id here
    failure: tuple[str, str] | None = None

    def on_failure(step: str, reason: str) -> None:
        nonlocal failure
        failure = failure or (step, reason)

    try:
        run_then_end(base, sid, cookie, _steps(base, sid, cookie, timeout), on_failure)
        if failure is None:
            _ok("end")
    except StepFail as exc:
        failure = (exc.step, str(exc))
    except Exception as exc:  # noqa: BLE001
        failure = ("terminal", f"unexpected error ({type(exc).__name__})")
    return failure


def main(argv: list[str]) -> int:
    if len(argv) > 2:
        print("usage: java_smoke.py [BASE_URL] (credentials: environment only)", file=sys.stderr)
        return 2
    base = (argv[1] if len(argv) == 2 else DEFAULT_BASE).rstrip("/")
    student = os.environ.get("SMOKE_ID", "")
    password = os.environ.get("SMOKE_PASSWORD", "")
    for name, value in (("SMOKE_ID", student), ("SMOKE_PASSWORD", password)):
        if not value:
            print(f"{name} is not set", file=sys.stderr)
            return 2
    try:
        timeout = float(os.environ.get("SMOKE_TIMEOUT", "60"))
    except ValueError:
        print("SMOKE_TIMEOUT must be a number of seconds", file=sys.stderr)
        return 2
    if not base.startswith(("http://", "https://")):
        print("BASE_URL must start with http:// or https://", file=sys.stderr)
        return 2
    failure = run(base, student, password, timeout)
    if failure:
        print(f"smoke failed: {failure[0]}: {failure[1]}", file=sys.stderr)
        if failure[0] == STOP_STEP:
            leave(1)  # do not wait for a worker thread stuck in a request
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
