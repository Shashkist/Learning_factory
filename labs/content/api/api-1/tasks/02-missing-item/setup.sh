#!/bin/sh
# Task 02-missing-item: a fresh API, ~/missing-id.txt holds a number from 7000 to 7999 that no item has (root keeps its own copy), ~/missing-code.txt is gone.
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

# Student-side helpers (root has no right to write the home folder or to signal student's processes).
stop_api() {
  su student -s /bin/sh -c '
    pkill -9 -f "python3 /opt/lab-api/[a]pp.py" >/dev/null 2>&1
    n=0
    while pgrep -f "python3 /opt/lab-api/[a]pp.py" >/dev/null 2>&1 && [ "$n" -lt 25 ]; do
      sleep 0.2; n=$((n + 1))
    done
    exit 0
  ' </dev/null
}

start_api() {
  su student -s /bin/sh -c '
    setsid nohup python3 /opt/lab-api/app.py >/dev/null 2>&1 </dev/null &
    exit 0
  ' </dev/null || return 1
  n=0
  while [ "$n" -lt 75 ]; do
    code=$(curl -s -m 2 -o /dev/null -w '%{http_code}' -H 'X-API-Key: lab-key-123' http://127.0.0.1:5000/secure)
    [ "$code" = 200 ] && return 0
    sleep 0.2
    n=$((n + 1))
  done
  echo "the lab API did not start" >&2
  return 1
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
clean_home missing-code.txt missing-id.txt
n=$((7000 + $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % 1000))
rm -f "$S/missing-id"
printf '%s\n' "$n" > "$S/missing-id" || exit 1
give_file missing-id.txt "$n" || exit 1
exit 0
