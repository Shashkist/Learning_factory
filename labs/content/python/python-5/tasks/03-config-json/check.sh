#!/bin/sh
# Task 03-config-json: ~/config.json has "debug" set to false, saved as valid, pretty JSON.
# Root decides (D52, D191). Only a small student-side reader runs as student: it looks at the file
# type (a link, a FIFO, a folder or an unreadable file is refused before any read) and copies at
# most 1 MB of the file into a pipe (the cap is inside `head`, so a huge file or a
# /dev/zero link never fills memory). Root then parses it as JSON and compares with the pristine
# config.json that setup kept where only root can write. Nothing of the student's home is run or
# imported, nothing is written there, and the student's text is never printed: every hint is made
# of fixed words, key names of the original file and numbers.
cd / || exit 1
# Root writes nothing to disk: the reader's output goes through a pipe and the checker script lives
# in a shell variable, so a student who fills /tmp or the disk cannot make the check go silent. If
# the checker cannot run at all, every item fails with one fixed hint.
N=4
fail_all() {
  i=1
  while [ "$i" -le "$N" ]; do
    echo "FAIL $i the check could not run on the lab machine (the disk may be full); free space with rm, then run the check again"
    i=$((i + 1))
  done
  exit 1
}
reader=$(cat <<'READER'
f=/home/student/config.json
if [ -L "$f" ]; then echo link
elif [ -p "$f" ]; then echo special
elif [ -d "$f" ]; then echo folder
elif [ ! -e "$f" ]; then echo missing
elif [ ! -f "$f" ]; then echo special
elif [ ! -r "$f" ]; then echo unreadable
elif [ "$(stat -c %s "$f" 2>/dev/null || echo 0)" -gt 1048576 ]; then echo big
else
  echo ok
  timeout -k 1 5 head -c 1048577 "$f" 2>/dev/null
fi
READER
) || fail_all
py=$(cat <<'PY'
import json
import re
import sys

NAME = "config.json"
TOTAL = 4
SELF = "~/" + NAME
PRISTINE = "/var/lib/lf-python5/config.json"


class DuplicateKey(ValueError):
    pass


def load():
    try:
        data = sys.stdin.buffer.read(1048576 + 4096)
    except OSError:
        data = b""
    status, _, body = data.partition(b"\n")
    return status.decode("ascii", "replace").strip(), body


def status_hint(status):
    return {
        "link": SELF + " is a link to another file; delete it with rm " + SELF + " and write a real file",
        "folder": SELF + " is a folder, not a file; delete it with rm -r " + SELF + " and restart the task to get the file back",
        "special": SELF + " is not a regular file (it is a pipe or a device); delete it with rm " + SELF + " and restart the task to get the file back",
        "unreadable": SELF + " exists but you cannot read it; make it readable with chmod 644 " + SELF,
        "big": SELF + " is larger than 1 MB; it should be the small original file with one value changed",
    }.get(
        status,
        "the file " + SELF + " does not exist (it was deleted or renamed); use Restart task to get the original back, then change it and save it under the same name",
    )


def finish(results):
    rc = 0
    first = 0
    for i in range(1, TOTAL + 1):
        if i <= len(results) and results[i - 1] is None:
            print("PASS %d" % i)
            continue
        rc = 1
        if i <= len(results):
            first = i
            print("FAIL %d %s" % (i, results[i - 1]))
        else:
            print("FAIL %d %s cannot be checked yet; fix item %d first" % (i, SELF, first))
    sys.exit(rc)


def same(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def no_duplicates(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise DuplicateKey()
        out[k] = v
    return out


def run():
    status, body = load()
    if not status:
        return ["the check could not look at " + SELF + " just now; run the check again"]
    if status != "ok":
        return [status_hint(status)]
    res = [None]
    try:
        with open(PRISTINE, encoding="utf-8") as fh:
            orig = json.load(fh)
    except (OSError, ValueError):
        return res + ["the starting file config.json of this task is missing on the lab machine; use Restart task to set it up again"]
    if not body.strip():
        return res + [SELF + " is empty; this happens when a file is opened with \"w\" before its old content was read, read the file first and only then open it for writing"]
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return res + [SELF + " is not valid UTF-8 text; write it again with json.dump"]
    tips = "look for a trailing comma, single quotes instead of double quotes, or True/False with a capital letter (JSON uses true and false)"
    try:
        got = json.loads(text)
    except json.JSONDecodeError as e:
        return res + [SELF + " is not valid JSON (%s, line %d, column %d); %s" % (e.msg, e.lineno, e.colno, tips)]
    except (ValueError, RecursionError):
        return res + [SELF + " is not valid JSON; " + tips]
    res.append(None)
    if not isinstance(got, dict):
        return res + [SELF + " is valid JSON but its top level is not an object; it should be the original object with the same keys"]
    if "debug" not in got:
        return res + ["the key \"debug\" is missing from " + SELF + "; it should still be there, with the value false"]
    d = got["debug"]
    if d is not False:
        if d is True:
            what = "is still true"
        elif isinstance(d, str):
            what = "is text; JSON false is written without quotes"
        elif d is None:
            what = "is null; it should be false"
        elif isinstance(d, (int, float)):
            what = "is a number; it should be the JSON value false"
        else:
            what = "is not the JSON value false"
        return res + ["\"debug\" in " + SELF + " " + what]
    try:
        json.loads(text, object_pairs_hook=no_duplicates)
    except DuplicateKey:
        return res + [SELF + " has an object with the same key twice; keep each key once"]
    for k, v in orig.items():
        if k == "debug":
            continue
        if k not in got:
            return res + ["the key \"%s\" is missing from %s; everything except debug must stay as it was" % (k, SELF)]
        if not same(got[k], v):
            return res + ["the value of the key \"%s\" in %s changed; everything except debug must stay as it was (a replace of every true in the file would change other values too)" % (k, SELF)]
    if set(got) != set(orig):
        return res + [SELF + " has a key that was not in the original file; everything except debug must stay as it was"]
    res.append(None)
    lines = text.splitlines()
    if len(lines) < 5 or not any(re.match(r'^(\t| {2,})"debug"\s*:', ln) for ln in lines):
        return res + [SELF + " is valid but not pretty printed; it should be spread over many lines with every key indented by at least 2 spaces, json.dump(data, f, indent=2) does that"]
    return res + [None]


try:
    results = run()
except Exception:
    results = [SELF + " could not be read as text; write it again as plain text"]
finish(results)
PY
) || fail_all
printf '%s\n' "$reader" | su student -s /bin/sh -c '/bin/sh -s' 2>/dev/null | python3 -I -c "$py"
rc=$?
[ "$rc" -le 1 ] || fail_all
exit "$rc"
