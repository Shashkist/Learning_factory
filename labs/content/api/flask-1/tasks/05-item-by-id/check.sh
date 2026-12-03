#!/bin/sh
# Task 05-item-by-id: GET /items/<id> gives the item (200) or 404 with a JSON error for an id that no item has.
# Root decides and never runs student code. The check first stops every process of student that
# holds port 5000 or runs an app.py (as student), so a server left running can neither fail the
# check nor answer for the file. It reads ~/app/app.py as a plain file only (never through a link,
# a pipe or a folder), starts `python3 ~/app/app.py` itself as student under ulimit -v 98304 and
# timeout (SIGKILL), waits at most 6 s for port 5000 (it stops waiting when the app has ended),
# asks it with hidden random requests (every call has a 2 s bound), and stops it again. The output
# of the app goes to /dev/null. Student text reaches a hint only as printable characters, cut short,
# and only through printf '%s' (D52, D191, D214).
cd / || exit 1
N=4
fail_all() {
  i=1
  while [ "$i" -le "$N" ]; do
    printf '%s\n' "FAIL $i the check could not run on the lab machine; run the check again"
    i=$((i + 1))
  done
  exit 1
}
py=$(cat <<'PY'
import http.client
import json
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
import time

STUDENT = ["su", "student", "-s", "/bin/sh", "-c"]
BAD = object()
DOWN = "the app stopped answering while the check was asking it; run python3 ~/app/app.py in a terminal and read what it prints"
NOT_YET = "this item cannot be checked until the app starts and answers on port 5000 (item 1)"

# Student-side helper (fed on stdin to python3 -I, run as student: root has no right to signal
# student's processes). stop: end every process of student that runs an app.py or holds port 5000.
# prep: stop, then say what ~/app/app.py is (a plain file, or a link, a folder, a pipe, ...).
HELPER = r"""
import os
import stat
import sys
import time

mode = sys.argv[1]
APP = "/home/student/app/app.py"
me = os.getuid()


def listeners():
    ino = set()
    for f in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            lines = open(f).read().splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            p = line.split()
            if p[3] == "0A" and int(p[1].rsplit(":", 1)[1], 16) == 5000:
                ino.add("socket:[" + p[9] + "]")
    return ino


def mine():
    out = []
    for d in os.listdir("/proc"):
        if not d.isdigit() or int(d) == os.getpid():
            continue
        try:
            if os.stat("/proc/" + d).st_uid == me:
                out.append(int(d))
        except OSError:
            pass
    return out


def runs_app(pid):
    try:
        cmd = open("/proc/%d/cmdline" % pid, "rb").read().decode("latin-1").split("\0")
        state = open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError):
        return False
    first = os.path.basename(cmd[0])
    return state != "Z" and (first.startswith("python") or first == "timeout") and any(
        os.path.basename(a) == "app.py" for a in cmd[1:]
    )


def holds(pid, ino):
    try:
        return any(os.readlink("/proc/%d/fd/%s" % (pid, fd)) in ino for fd in os.listdir("/proc/%d/fd" % pid))
    except OSError:
        return False


def parent_of(pid):
    try:
        return int(open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[1])
    except (OSError, IndexError, ValueError):
        return 0


def under(pid, root):
    for _ in range(64):
        if pid == root:
            return True
        if pid <= 1:
            return False
        pid = parent_of(pid)
    return False


def owned_by(root):
    ino = listeners()
    holders = [p for p in mine() if holds(p, ino)] if ino else []
    return bool(holders) and all(under(p, root) for p in holders)


def stop():
    end = time.monotonic() + 2
    while time.monotonic() < end:
        ino = listeners()
        hit = [p for p in mine() if runs_app(p) or (ino and holds(p, ino))]
        if not hit:
            return
        for p in hit:
            try:
                os.kill(p, 9)
            except OSError:
                pass
        time.sleep(0.1)


def file_state():
    try:
        st = os.lstat(APP)
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "unreadable"
    if stat.S_ISLNK(st.st_mode):
        return "link"
    if stat.S_ISDIR(st.st_mode):
        return "folder"
    if not stat.S_ISREG(st.st_mode):
        return "special"
    if st.st_size > 65536:
        return "big"
    return "ok" if os.access(APP, os.R_OK) else "unreadable"


if mode == "owner":
    print("yes" if owned_by(int(sys.argv[2])) else "no")
else:
    stop()
    if mode == "prep":
        print(file_state())
    print("busy" if listeners() else "free")
"""

# The app runs as student, in ~/app, with 96 MB of memory (D214), and the whole group ends
# with SIGKILL after 13 s, whatever the app does with SIGTERM.
LAUNCH = (
    "cd /home/student/app 2>/dev/null || exit 1; ulimit -v 98304 2>/dev/null; "
    "exec timeout -s KILL 13 env -u PYTHONPATH -u PYTHONSTARTUP -u PYTHONHOME "
    "python3 -s -B /home/student/app/app.py"
)

FILE_HINTS = {
    "missing": "the file ~/app/app.py does not exist; the task setup writes it, use Restart task to get it back",
    "link": "~/app/app.py is a link to another file; delete it with rm ~/app/app.py and write a real file",
    "folder": "~/app/app.py is a folder, not a file; delete it with rm -r ~/app/app.py and write a file with that name",
    "special": "~/app/app.py is not a regular file (it is a pipe or a device); delete it with rm ~/app/app.py and write a file",
    "big": "~/app/app.py is far too big for this task (over 64 KB); a small API is a few dozen lines",
    "unreadable": "~/app/app.py cannot be read; make it readable with chmod 644 ~/app/app.py",
}


def safe(value, n=40):
    """Text from the app for a hint: printable ASCII only, one line, cut to n characters."""
    if isinstance(value, bytes):
        value = value.decode("latin-1")
    return re.sub(r"[^\x20-\x7e]+", " ", str(value)).strip()[:n]


def run_student(mode, timeout=8):
    try:
        res = subprocess.run(
            STUDENT + ["python3 -I - " + mode], input=HELPER.encode(), capture_output=True, timeout=timeout
        )
        return res.stdout.decode("ascii", "replace").split()
    except (OSError, subprocess.SubprocessError):
        return []


class R:
    """One answer of the app: status, Content-Type and the body parsed as JSON (BAD when it is not)."""

    def __init__(self, status, ctype, data):
        self.status = status
        self.ctype = ctype or ""
        try:
            self.json = json.loads(data.decode("utf-8"))
        except (ValueError, RecursionError):
            self.json = BAD

    def is_json(self):
        return self.ctype.split(";")[0].strip().lower() == "application/json"


class Api:
    """Calls to the student's app; after the first failure (refused, reset, no answer in 2 s) every call is skipped."""

    def __init__(self):
        self.down = False

    def call(self, method, path, body=None, ctype=None):
        if self.down:
            return None
        try:
            conn = http.client.HTTPConnection("127.0.0.1", 5000, timeout=2)
            headers = {"Connection": "close"}
            if ctype:
                headers["Content-Type"] = ctype
            conn.request(method, path, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read(65537)
            out = R(resp.status, resp.getheader("Content-Type"), data)
            conn.close()
            return out
        except (OSError, http.client.HTTPException):
            self.down = True
            return None

    def get(self, path):
        return self.call("GET", path)

    def post(self, path, obj):
        return self.call("POST", path, json.dumps(obj), "application/json")

    def post_raw(self, path, text, ctype):
        return self.call("POST", path, text, ctype)


def ok_id(value):
    return isinstance(value, int) and not isinstance(value, bool)


def status_hint(r, what, want, tip):
    """None when r answered with the wanted status, else a hint."""
    if r is None:
        return DOWN
    if r.status == want:
        return None
    if r.status in (404, 405):
        return "%s answered %d, so the route is not there yet; add %s" % (what, r.status, tip)
    return "%s answered %d, it must answer %d" % (what, r.status, want)


def wait_port(proc):
    """up when something accepts on 127.0.0.1:5000, dead when the app ended, never after 6 s."""
    end = time.monotonic() + 6
    while True:
        try:
            socket.create_connection(("127.0.0.1", 5000), timeout=0.5).close()
            return "up"
        except OSError:
            pass
        if proc.poll() is not None:
            return "dead"
        if time.monotonic() >= end:
            return "never"
        time.sleep(0.1)


class Timeout(Exception):
    pass


def _alarm(_signum, _frame):
    raise Timeout()


def start_and_test(results, tests):
    out = run_student("prep")
    state = out[0] if out else ""
    if state != "ok":
        results.append(FILE_HINTS.get(state, "the file ~/app/app.py does not exist; the task setup writes it, use Restart task to get it back"))
        return None
    if out[-1:] != ["free"]:
        results.append("port 5000 is still held by another program of yours after the check stopped it; end it (look for a loop that starts a server again) and run the check again")
        return None
    proc = subprocess.Popen(
        STUDENT + [LAUNCH], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True,
    )
    up = wait_port(proc)
    if up == "dead":
        results.append("python3 ~/app/app.py stopped by itself instead of serving on port 5000; run it in a terminal and read the error it prints")
        return proc
    if up == "never":
        results.append('python3 ~/app/app.py did not listen on 127.0.0.1 port 5000 within 6 seconds; the file must end with app.run(host="127.0.0.1", port=5000) inside if __name__ == "__main__":')
        return proc
    if run_student("owner %d" % proc.pid) != ["yes"]:
        results.append("something else holds port 5000, not python3 ~/app/app.py; end the other server (look for a loop that starts one again) and run the check again")
        return proc
    api = Api()
    if api.get("/") is None:
        results.append("the app listens on port 5000 but does not answer a request; look at what it does in a terminal with python3 ~/app/app.py")
        return proc
    results.append(None)
    tests(api, results)
    return proc


def main(total, tests):
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(10)
    results = []
    proc = None
    try:
        proc = start_and_test(results, tests)
    except Timeout:
        results.append("the check ran out of time (the app may be stuck); use Restart task and try again")
    except Exception:
        results.append("the check could not finish; run the check again")
    signal.alarm(0)
    run_student("stop", 4)
    if proc is not None:
        try:
            proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            proc.kill()
    while len(results) < total:
        results.append(NOT_YET if len(results) else "the check could not run; run the check again")
    rc = 0
    for i in range(1, total + 1):
        hint = results[i - 1]
        if hint is None:
            print("PASS %d" % i)
        else:
            rc = 1
            print("FAIL %d %s" % (i, (re.sub(r"[^\x20-\x7e]+", " ", hint).strip() or "this item failed")[:300]))
    sys.exit(rc)


def tests(api, results):
    name = "desk-" + secrets.token_hex(3)
    made = api.post("/items", {"name": name})
    cid = made.json.get("id") if made is not None and isinstance(made.json, dict) else None
    if made is None:
        results.append(DOWN)
    elif made.status != 201 or not ok_id(cid):
        results.append("the check could not create an item first: POST /items must answer 201 with the new item (task 3)")
    else:
        h = None
        for path, want in (("/items/%d" % cid, (cid, name)), ("/items/1", (1, "pen"))):
            r = api.get(path)
            if r is None:
                h = DOWN
            elif r.status == 404:
                h = "GET %s answered 404 for an item that exists; look the id up in the live ITEMS list, new items are in it too" % path
            elif r.status != 200:
                h = "GET %s answered %d, it must answer 200 for an item that exists" % (path, r.status)
            elif not isinstance(r.json, dict) or (r.json.get("id"), r.json.get("name")) != want:
                h = "GET %s must answer with that item as JSON, like {\"id\": %d, \"name\": \"%s\"}" % (path, want[0], want[1])
            if h:
                break
        results.append(h)
    missing = []
    while len(missing) < 2:
        n = 1000 + secrets.randbelow(99000)
        if n != cid and n not in missing:
            missing.append(n)
    first = None
    h = None
    for key in [str(n) for n in missing] + ["abc"]:
        r = api.get("/items/" + key)
        if first is None:
            first = r
        if r is None:
            h = DOWN
            break
        if r.status != 404:
            h = ("GET /items/%s answered %d. An item that does not exist must answer 404 Not Found: return jsonify({\"error\": ...}), 404. "
                 "200 with an error text is not the same, clients look at the status" % (key, r.status))
            break
    results.append(h)
    if first is None:
        results.append(DOWN)
    elif not isinstance(first.json, dict) or "error" not in first.json:
        results.append('the reply for a missing item needs a JSON body with an "error" key, like {"error": "item not found"}')
    else:
        results.append(None)


main(4, tests)
PY
) || fail_all
out=$(python3 -I -c "$py" 2>/dev/null </dev/null)
rc=$?
lines=$(printf '%s' "$out" | grep -c '^\(PASS\|FAIL\) [0-9]')
if [ "$rc" -gt 1 ] || [ "$lines" -ne "$N" ]; then fail_all; fi
printf '%s' "$out"
echo
exit "$rc"
