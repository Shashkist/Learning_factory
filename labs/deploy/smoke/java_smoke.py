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
import sys

from tasks import (
    CHECK_KEYS,
    StepFail,
    contract,
    main,
    ok,
    post,
    prompt,
    type_line,
    wait,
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
    return i >= 0 and prompt(buf[i:])


async def _steps(base: str, sid: str, cookie: str, timeout: float) -> None:
    url = ("wss" if base.startswith("https") else "ws") + base[base.index("://") :]
    task = f"/api/sessions/{sid}/tasks/{TASK}"
    try:
        ws = await _open(f"{url}/s/{sid}/term/ws", cookie, timeout, base)
    except Exception as exc:  # noqa: BLE001
        raise StepFail("terminal", f"terminal websocket failed ({type(exc).__name__})") from None
    async with ws:
        await ws.send(json.dumps({"AuthToken": "", "columns": 80, "rows": 24}).encode())
        await wait(ws, prompt, timeout, "terminal", "no shell prompt in the terminal")
        ok("terminal")

        await post("show", base, f"{task}/show", cookie)
        ok("show")

        res = await post("check-fail", base, f"{task}/check", cookie)
        contract("check-fail", res, CHECK_KEYS)
        items = res.get("checklist")
        if res.get("passed") is not False:
            raise StepFail("check-fail", "the check passed before the change")
        if (
            not isinstance(items, list) or not items or not isinstance(items[0], dict)
            or items[0].get("passed") is not False
            or "missing" not in str(items[0].get("hint"))
        ):
            raise StepFail("check-fail", "expected item 1 failed with a hint saying missing")
        ok("check-fail")

        await type_line(ws, ANSWER)
        await wait(ws, _fix_done, timeout, "fix", "no shell prompt after the change")
        ok("fix")

        res = await post("check-pass", base, f"{task}/check", cookie)
        contract("check-pass", res, CHECK_KEYS)
        if res.get("passed") is not True:
            raise StepFail("check-pass", "the check still fails after the change")
        ok("check-pass")


if __name__ == "__main__":
    sys.exit(main(sys.argv, LAB_ID, _steps))
