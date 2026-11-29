#!/bin/sh
# Task 04-users-json: ~/users.json is users.csv converted to JSON (a list of objects).
# Root decides (D52, D191). Only a small student-side reader runs as student: it looks at the file
# type (a link, a FIFO, a folder or an unreadable file is refused before any read) and copies at
# most 1 MB of the file into a pipe (the cap is inside `head`, so a huge file or a
# /dev/zero link never fills memory). Root then parses it as JSON and compares with the pristine
# users.csv that setup kept where only root can write. Nothing of the student's home is run or
# imported, nothing is written there, and the student's text is never printed: every hint is made
# of fixed words, column names of the original file and numbers.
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
f=/home/student/users.json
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
import csv
import io
import json
import re
import sys

NAME = "users.json"
TOTAL = 4
SELF = "~/" + NAME
PRISTINE = "/var/lib/lf-python5/users.csv"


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
        "folder": SELF + " is a folder, not a file; delete it with rm -r " + SELF + " and write a file with that name",
        "special": SELF + " is not a regular file (it is a pipe or a device); delete it with rm " + SELF + " and write a regular file",
        "unreadable": SELF + " exists but you cannot read it; make it readable with chmod 644 " + SELF,
        "big": SELF + " is larger than 1 MB; it should hold only the users of users.csv",
    }.get(
        status,
        "the file " + SELF + " does not exist; write the JSON into it from your Python script, for example with open(\"" + NAME + "\", \"w\") and json.dump",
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


def cell_ok(value, cell):
    if type(value) is str:
        return value == cell
    return type(value) is int and re.fullmatch(r"-?[0-9]+", cell) is not None and value == int(cell)


def run():
    status, body = load()
    if not status:
        return ["the check could not look at " + SELF + " just now; run the check again"]
    if status != "ok":
        return [status_hint(status)]
    res = [None]
    try:
        with open(PRISTINE, encoding="utf-8", newline="") as fh:
            rows = [r for r in csv.reader(io.StringIO(fh.read(), newline="")) if r]
        header, data = rows[0], rows[1:]
    except (OSError, ValueError, IndexError):
        return res + ["the starting file users.csv of this task is missing on the lab machine; use Restart task to set it up again"]
    if not body.strip():
        return res + [SELF + " is empty; write the list into it with json.dump (a file opened with \"w\" and never written to stays empty)"]
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return res + [SELF + " is not valid UTF-8 text; write it again with json.dump"]
    try:
        got = json.loads(text)
    except json.JSONDecodeError as e:
        return res + [
            SELF + " is not valid JSON (%s, line %d, column %d); look for a trailing comma, single quotes instead of double quotes, or Python text such as a printed list" % (e.msg, e.lineno, e.colno)
        ]
    except (ValueError, RecursionError):
        return res + [SELF + " is not valid JSON; use json.dump to write it"]
    res.append(None)
    keys = ", ".join(header)
    if not isinstance(got, list):
        return res + [SELF + " is valid JSON but its top level is not a list; it should be a list with one object for each row of users.csv"]
    for i, entry in enumerate(got, start=1):
        if not isinstance(entry, dict):
            return res + ["entry %d of the list in %s is not an object; each row of users.csv should become one object with the keys %s (csv.DictReader gives such a dict for each row)" % (i, SELF, keys)]
    if len(got) != len(data):
        return res + ["the list in %s has %d entries but users.csv has %d data rows; the header row is not a user, and every row becomes one entry" % (SELF, len(got), len(data))]
    for i, entry in enumerate(got, start=1):
        if set(entry) != set(header):
            return res + ["entry %d of the list in %s does not have exactly the keys %s; the keys are the column names of the header" % (i, SELF, keys)]
    res.append(None)
    for i, (entry, row) in enumerate(zip(got, data), start=1):
        for key, cell in zip(header, row):
            if not cell_ok(entry[key], cell):
                return res + ["in entry %d of %s the value of \"%s\" is not the cell of row %d of users.csv; the entries must follow the order of the rows, and a value is the cell text exactly as written (a whole number may be an integer)" % (i, SELF, key, i)]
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
