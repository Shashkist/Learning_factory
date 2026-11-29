#!/bin/sh
# Task 07-secure-key: ~/secure-codes.txt holds 401 then 200, and ~/secure.json holds the live token.
# Root decides (D52, D191). The server is the source of truth: the check asks it and never changes
# its data. Student files are read as student (never through a link, a FIFO or a folder, at most 1 MB),
# values that must not be changed live in /var/lib/lf-api (root only), every call to the API has a time
# bound, and student text reaches a hint only as printable characters, cut short.
cd / || exit 1
N=2
fail_all() {
  i=1
  while [ "$i" -le "$N" ]; do
    printf '%s\n' "FAIL $i the check could not run on the lab machine; run the check again"
    i=$((i + 1))
  done
  exit 1
}
py=$(cat <<'PY'
import base64
import http.client
import json
import re
import signal
import subprocess
import sys

HOME = "/home/student"
STATE = "/var/lib/lf-api"
KEY = "lab-key-123"
BASE = "http://127.0.0.1:5000"
RESTART = "use Restart task to start this task again"
LIMIT = 1048576


def safe(value, n=40):
    """Student text for a hint: printable ASCII only, one line, cut to n characters."""
    if isinstance(value, bytes):
        value = value.decode("latin-1")
    value = re.sub(r"[^\x20-\x7e]+", " ", value).strip()
    return value[:n]


class Api:
    """Calls to the lab API; after the first failure every other call is skipped."""

    def __init__(self):
        self.down = False

    def call(self, method, path, headers=None):
        if self.down:
            return None
        try:
            conn = http.client.HTTPConnection("127.0.0.1", 5000, timeout=3)
            conn.request(method, path, headers=headers or {})
            resp = conn.getresponse()
            body = resp.read(LIMIT + 1)
            conn.close()
            return resp.status, body
        except (OSError, http.client.HTTPException):
            self.down = True
            return None

    def items(self):
        """The live items (a list of dicts) or None."""
        got = self.call("GET", "/items")
        if not got or got[0] != 200:
            return None
        try:
            data = json.loads(got[1])
            items = data["items"]
        except (ValueError, KeyError, TypeError, RecursionError):
            return None
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            return None
        return items

    def token(self):
        got = self.call("GET", "/secure", {"X-API-Key": KEY})
        if not got or got[0] != 200:
            return None
        try:
            tok = json.loads(got[1])["token"]
        except (ValueError, KeyError, TypeError, RecursionError):
            return None
        return tok if isinstance(tok, str) else None


READER = r'''
import base64, json, os, stat

NAMES = @@NAMES@@
LIMIT = 1048576
out = {}
for name in NAMES:
    path = "/home/student/" + name
    state, data = "ok", b""
    try:
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            state = "link"
        elif stat.S_ISDIR(st.st_mode):
            state = "folder"
        elif not stat.S_ISREG(st.st_mode):
            state = "special"
        elif st.st_size > LIMIT:
            state = "big"
        else:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    state = "special"
                else:
                    while len(data) <= LIMIT:
                        chunk = os.read(fd, LIMIT + 1 - len(data))
                        if not chunk:
                            break
                        data += chunk
                    if len(data) > LIMIT:
                        state, data = "big", b""
            finally:
                os.close(fd)
    except FileNotFoundError:
        state = "missing"
    except OSError:
        state = "unreadable"
    out[name] = [state, base64.b64encode(data).decode("ascii")]
print(json.dumps(out))
'''


def read_files(names):
    """Read student files as student: {name: (state, bytes)}. Never follows a link, never blocks."""
    code = READER.replace("@@NAMES@@", repr(list(names)))
    fail = {n: ("unreadable", b"") for n in names}
    try:
        res = subprocess.run(
            ["su", "student", "-s", "/bin/sh", "-c", "python3 -I -"],
            input=code.encode(), capture_output=True, timeout=8,
        )
        data = json.loads(res.stdout.decode("ascii", "replace"))
        return {n: (data[n][0], base64.b64decode(data[n][1])) for n in names}
    except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.SubprocessError):
        return fail


def file_problem(name, state):
    """A hint for a student file that cannot be read as a plain file, or None when it can."""
    me = "~/" + name
    return {
        "missing": "the file " + me + " does not exist yet",
        "link": me + " is a link to another file; delete it with rm " + me + " and write a real file",
        "folder": me + " is a folder, not a file; delete it with rm -r " + me + " and write a file with that name",
        "special": me + " is not a regular file (it is a pipe or a device); delete it with rm " + me + " and write a regular file",
        "big": me + " is larger than 1 MB; it should hold only a few lines",
        "unreadable": me + " exists but cannot be read; make it readable with chmod 644 " + me + "",
    }.get(state)


def root_value(name):
    """A root-only copy that setup made (a number), or None."""
    try:
        with open(STATE + "/" + name, "rb") as fh:
            raw = fh.read(32).strip()
    except OSError:
        return None
    return int(raw) if re.fullmatch(rb"[0-9]{1,9}", raw) else None


def finish(results, total):
    """Print one protocol line per item; results[i] is None (PASS) or a hint (FAIL)."""
    rc = 0
    for i in range(1, total + 1):
        hint = results[i - 1] if i <= len(results) else "this item could not be checked; " + RESTART
        if hint is None:
            print("PASS %d" % i)
        else:
            rc = 1
            hint = re.sub(r"[^\x20-\x7e]+", " ", hint).strip() or "this item failed"
            print("FAIL %d %s" % (i, hint[:300]))
    sys.exit(rc)


class Timeout(Exception):
    pass


def _alarm(_signum, _frame):
    raise Timeout()


def main(total, run):
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(14)
    results = []
    try:
        run(results)
    except Timeout:
        results.append("the check ran out of time (the lab API may be stuck); " + RESTART)
    except Exception:
        results.append("the check could not read your result; run the check again")
    signal.alarm(0)
    # an item that was not decided stays failed, with the reason of the last decided one
    while len(results) < total:
        results.append(results[-1] if results and results[-1] else "this item could not be checked yet; fix the item before it first")
    finish(results, total)


PROBE = r"""
import os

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
state = "other" if ino else "none"
APP = os.path.realpath("/opt/lab-api/app.py")
if ino:
    for pid in [d for d in os.listdir("/proc") if d.isdigit()]:
        try:
            cmd = open("/proc/" + pid + "/cmdline", "rb").read().decode("latin-1").split("\0")
            if not os.path.basename(cmd[0]).startswith("python"):
                continue
            cwd = os.readlink("/proc/" + pid + "/cwd")
            if not any(a.endswith("app.py") and os.path.realpath(os.path.join(cwd, a)) == APP for a in cmd[1:]):
                continue
            for fd in os.listdir("/proc/" + pid + "/fd"):
                if os.readlink("/proc/" + pid + "/fd/" + fd) in ino:
                    state = "lab"
        except OSError:
            continue
print(state)
"""


def lab_state():
    try:
        res = subprocess.run(
            ["su", "student", "-s", "/bin/sh", "-c", "python3 -I -"],
            input=PROBE.encode(), capture_output=True, timeout=6,
        )
        return res.stdout.decode("ascii", "replace").strip()
    except (OSError, subprocess.SubprocessError):
        return "none"


def no_api():
    """The hint for a lab API that does not answer: say what holds port 5000 when it is not the lab API."""
    state = lab_state()
    if state == "other":
        return "port 5000 is held by another program, not the lab API; stop that program, then " + RESTART
    if state == "lab":
        return "the lab API is running but does not answer; " + RESTART
    return "the lab API does not answer on 127.0.0.1:5000; " + RESTART

def run(results):
    api = Api()
    files = read_files(["secure-codes.txt", "secure.json"])
    name = "secure-codes.txt"
    state, data = files[name]
    prob = file_problem(name, state)
    if prob:
        results.append(prob + "; it holds the two status codes of /secure, one per line: without the header, then with it")
    elif data.split() == [b"401", b"200"]:
        results.append(None)
    else:
        results.append("~/secure-codes.txt should hold 401 (call without the header) and then 200 (call with -H 'X-API-Key: lab-key-123'), one per line; it holds '" + safe(b" ".join(data.split()), 30) + "'")
    name = "secure.json"
    state, data = files[name]
    prob = file_problem(name, state)
    if prob:
        results.append(prob + "; save the body of the call that worked: curl -s -H 'X-API-Key: lab-key-123' http://127.0.0.1:5000/secure > ~/secure.json")
        return
    try:
        token = json.loads(data.decode("utf-8")).get("token")
    except (ValueError, AttributeError, RecursionError):
        results.append("~/secure.json is not the JSON reply of /secure; save the body of the call made with -H 'X-API-Key: lab-key-123'")
        return
    live = api.token()
    if live is None:
        results.append("the token cannot be compared with the server until it answers; " + RESTART)
    elif token == live:
        results.append(None)
    else:
        results.append("the body in ~/secure.json has no valid token; the call must carry -H 'X-API-Key: lab-key-123', and the token changes on every start, so save a new reply")


main(2, run)
PY
) || fail_all
out=$(python3 -I -c "$py" 2>/dev/null)
rc=$?
lines=$(printf '%s' "$out" | grep -c '^\(PASS\|FAIL\) [0-9]')
if [ "$rc" -gt 1 ] || [ "$lines" -ne "$N" ]; then fail_all; fi
printf '%s' "$out"
echo
exit "$rc"
