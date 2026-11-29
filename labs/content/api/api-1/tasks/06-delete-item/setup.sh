#!/bin/sh
# Task 06-delete-item: a fresh API with an item named scrap; its id is in ~/delete-id.txt (root keeps a copy), ~/delete-code.txt is gone.
# Runs as root; safe to run again. The API code is written again every time, so the task also
# works when /opt/lab-api was removed. Student files are removed whatever they are.
umask 022
S=/var/lib/lf-api
APP=/opt/lab-api/app.py

# The lab API is root-owned code that setup always writes again, so the task works even when
# /opt/lab-api was removed. The state folder keeps root-only copies that the check trusts.
mkdir -p /opt/lab-api "$S" || exit 1
chmod 0755 /opt/lab-api
chmod 0700 "$S"
cat > "$APP" <<'LAB_APP'
"""Lab API for the REST lab (api-1): a tiny Flask service with items and one secured route.

Listens on 127.0.0.1:5000 only and keeps its data in memory. Every start makes new codes, a new
token and a new first id for created items. All the values here are fake lab data.
"""
import secrets
import threading

from flask import Flask, jsonify, request

KEY = "lab-key-123"
TOKEN = "TOK-" + secrets.token_hex(4)

app = Flask(__name__)
app.json.sort_keys = False
lock = threading.Lock()
items = {
    1: {"id": 1, "name": "notebook", "code": "LAB-" + secrets.token_hex(4)},
    2: {"id": 2, "name": "pencil", "code": "LAB-" + secrets.token_hex(4)},
    3: {"id": 3, "name": "ruler", "code": "LAB-" + secrets.token_hex(4)},
}
next_id = [100 + secrets.randbelow(800)]


def error(status, text):
    return jsonify({"error": text}), status


def json_body():
    """The JSON object of the request, or None; the caller has checked the Content-Type."""
    data = request.get_json(silent=True)
    if isinstance(data, dict) and isinstance(data.get("name"), str) and data["name"].strip():
        return data
    return None


@app.errorhandler(404)
def not_found(_):
    return error(404, "not found")


@app.errorhandler(405)
def not_allowed(_):
    return error(405, "method not allowed")


@app.get("/items")
def list_items():
    with lock:
        return jsonify({"items": [items[i] for i in sorted(items)]})


@app.get("/items/<int:item_id>")
def get_item(item_id):
    with lock:
        if item_id not in items:
            return error(404, "no item with id %d" % item_id)
        return jsonify(items[item_id])


@app.post("/items")
def create_item():
    if request.mimetype != "application/json":
        return error(415, "send the body as JSON with the header Content-Type: application/json")
    data = json_body()
    if data is None:
        return error(400, 'the body must be a JSON object like {"name": "..."}')
    with lock:
        item_id = next_id[0]
        next_id[0] += 1
        items[item_id] = {"id": item_id, "name": data["name"], "code": "LAB-" + secrets.token_hex(4)}
        return jsonify(items[item_id]), 201


@app.put("/items/<int:item_id>")
def update_item(item_id):
    if request.mimetype != "application/json":
        return error(415, "send the body as JSON with the header Content-Type: application/json")
    data = json_body()
    if data is None:
        return error(400, 'the body must be a JSON object like {"name": "..."}')
    with lock:
        if item_id not in items:
            return error(404, "no item with id %d" % item_id)
        items[item_id]["name"] = data["name"]
        return jsonify(items[item_id])


@app.delete("/items/<int:item_id>")
def delete_item(item_id):
    with lock:
        if item_id not in items:
            return error(404, "no item with id %d" % item_id)
        del items[item_id]
    return "", 204


@app.get("/secure")
def secure():
    if request.headers.get("X-API-Key") != KEY:
        return error(401, "missing or wrong X-API-Key header")
    return jsonify({"token": TOKEN, "message": "welcome to the secure area"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False, threaded=True)
LAB_APP
chmod 0644 "$APP" || exit 1

# Port 5000 helper (Python, fed on stdin so that no process shows its text in a command line).
LFPORT=$(cat <<'PY'
import os
import pwd
import sys
import time
import http.client

APP = os.path.realpath("/opt/lab-api/app.py")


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


def pids():
    return [int(d) for d in os.listdir("/proc") if d.isdigit() and int(d) != os.getpid()]


def is_app(pid):
    """True when the process runs the lab API script, however it was started (python3 -u, a relative path)."""
    try:
        cmd = open("/proc/%d/cmdline" % pid, "rb").read().decode("latin-1").split("\0")
        if not os.path.basename(cmd[0]).startswith("python"):
            return False
        cwd = os.readlink("/proc/%d/cwd" % pid)
        return any(a.endswith("app.py") and os.path.realpath(os.path.join(cwd, a)) == APP for a in cmd[1:])
    except OSError:
        return False


def holds(pid, ino):
    try:
        return any(os.readlink("/proc/%d/fd/%s" % (pid, fd)) in ino for fd in os.listdir("/proc/%d/fd" % pid))
    except OSError:
        return False


def owner(pid):
    try:
        return os.stat("/proc/%d" % pid).st_uid
    except OSError:
        return -1


mode = sys.argv[1]
if mode == "stop":  # as student: end every own process that runs the lab API or holds port 5000
    me = os.getuid()
    end = time.monotonic() + 3
    while time.monotonic() < end:
        ino = listeners()
        hit = [p for p in pids() if owner(p) == me and (is_app(p) or (ino and holds(p, ino)))]
        if not hit:
            break
        for p in hit:
            try:
                os.kill(p, 9)
            except OSError:
                pass
        time.sleep(0.15)
elif mode == "free":  # as root: wait until nothing listens on port 5000
    end = time.monotonic() + 2
    while listeners() and time.monotonic() < end:
        time.sleep(0.15)
    if listeners():
        print("port 5000 is held by a program that is not the lab API and that setup may not stop", file=sys.stderr)
        sys.exit(3)
elif mode == "wait":  # as student: the process that owns port 5000 must be the lab API started by setup, and answer
    uid = pwd.getpwnam("student").pw_uid
    end = time.monotonic() + float(sys.argv[2])
    other = False
    while time.monotonic() < end:
        ino = listeners()
        ours = [p for p in pids() if ino and holds(p, ino) and owner(p) == uid and is_app(p)]
        if ino and not ours:
            other = True
            break
        if ours:
            try:
                conn = http.client.HTTPConnection("127.0.0.1", 5000, timeout=max(0.5, min(2, end - time.monotonic())))
                conn.request("GET", "/secure", headers={"X-API-Key": "lab-key-123"})
                if conn.getresponse().status == 200:
                    sys.exit(0)
            except (OSError, http.client.HTTPException):
                pass
        time.sleep(0.2)
    print("port 5000 is held by another program, not the lab API" if other else "the lab API did not start", file=sys.stderr)
    sys.exit(3 if other else 4)
PY
)

# Student-side helpers (root has no right to write the home folder or to signal student's processes).
# stop_api ends every student process that runs the lab API (however it was started) or holds port 5000.
stop_api() {
  printf '%s\n' "$LFPORT" | su student -s /bin/sh -c 'python3 -I - stop' >/dev/null 2>&1
  return 0
}

# start_api: about 14 s at most (the manager ends a setup at 40 s). It fails when another program holds
# port 5000 or when the process that owns the port is not the lab API that was just started.
start_api() {
  printf '%s\n' "$LFPORT" | python3 -I - free || return 1
  su student -s /bin/sh -c '
    setsid nohup python3 /opt/lab-api/app.py >/dev/null 2>&1 </dev/null &
    exit 0
  ' </dev/null || return 1
  printf '%s\n' "$LFPORT" | su student -s /bin/sh -c 'python3 -I - wait 9'
}

# clean_home NAME...: remove the student's files (a file, link, FIFO or folder, whatever its mode).
clean_home() {
  su student -s /bin/sh -c '
    chmod u+rwx /home/student 2>/dev/null
    cd /home/student || exit 1
    for f in "$@"; do
      if [ -d "$f" ] && [ ! -L "$f" ]; then chmod -R u+rwX -- "$f" 2>/dev/null; fi
      rm -rf -- "$f"
    done
    exit 0
  ' lf "$@" </dev/null
}

# give_file NAME VALUE: write ~/NAME for the student (VALUE is a number made by this script).
give_file() {
  su student -s /bin/sh -c '
    cd /home/student || exit 1
    printf "%s\n" "$2" > "$1"
  ' lf "$1" "$2" </dev/null
}

# new_item NAME: create an item through the API and print its id.
new_item() {
  curl -s -m 5 -X POST -H 'Content-Type: application/json' -d "{\"name\": \"$1\"}" http://127.0.0.1:5000/items |
    python3 -c 'import json, sys; print(int(json.load(sys.stdin)["id"]))'
}
stop_api
start_api || exit 1
clean_home delete-code.txt delete-id.txt
id=$(new_item scrap) || exit 1
rm -f "$S/delete-id"
printf '%s\n' "$id" > "$S/delete-id" || exit 1
give_file delete-id.txt "$id" || exit 1
exit 0
