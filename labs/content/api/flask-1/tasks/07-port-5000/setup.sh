#!/bin/sh
# Task 07-port-5000: ~/app/app.py is the starting state of this task (the earlier tasks are already in it).
# Runs as root; safe to run again. The work is done as student (root cannot write the home folder):
# a server that student left on port 5000 is stopped, then ~/app is removed whatever it is (a file,
# a link, a folder, a pipe) and written again. Nothing is started.
umask 022
LFSTOP=$(cat <<'PY'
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


def stop():
    end = time.monotonic() + 3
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


stop()
if mode == "prep":
    print(file_state())
PY
)
printf '%s\n' "$LFSTOP" | su student -s /bin/sh -c 'python3 -I - stop' >/dev/null 2>&1

APP=$(cat <<'LAB_APP'
from flask import Flask, jsonify, request

app = Flask(__name__)

# The data lives in this list, in memory. Every item has an id and a name.
ITEMS = [{"id": 1, "name": "pen"}, {"id": 2, "name": "notebook"}]


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/items")
def list_items():
    return jsonify(ITEMS)


@app.route("/items", methods=["POST"])
def add_item():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("name"), str) or not data["name"].strip():
        return jsonify({"error": "name must be a non-empty string"}), 400
    item = {"id": len(ITEMS) + 1, "name": data["name"]}
    ITEMS.append(item)
    return jsonify(item), 201


@app.route("/items/<int:item_id>")
def get_item(item_id):
    for item in ITEMS:
        if item["id"] == item_id:
            return jsonify(item)
    return jsonify({"error": "item not found"}), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)
LAB_APP
)
printf '%s\n' "$APP" | su student -s /bin/sh -c '
umask 022
cd /home/student || exit 1
chmod u+rwx /home/student 2>/dev/null
if [ -d app ] && [ ! -L app ]; then chmod -R u+rwX -- app 2>/dev/null; fi
rm -rf -- app
mkdir app || exit 1
cat > app/app.py
'
exit $?
