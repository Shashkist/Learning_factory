#!/bin/sh
# Task 02-big-rows: ~/big.csv holds the header and the rows of sales.csv with amount over 100.
# Root decides (D52, D191). Only a small student-side reader runs as student: it looks at the file
# type (a link, a FIFO, a folder or an unreadable file is refused before any read) and copies at
# most 1 MB of the file into a pipe (the cap is inside `head`, so a huge file or a
# /dev/zero link never fills memory). Root then parses it as CSV and compares with the pristine
# sales.csv that setup kept where only root can write. Nothing of the student's home is run or
# imported, nothing is written there, and the student's text is never printed: every hint is made
# of fixed words and numbers.
cd / || exit 1
# Root writes nothing to disk: the reader's output goes through a pipe and the checker script lives
# in a shell variable, so a student who fills /tmp or the disk cannot make the check go silent. If
# the checker cannot run at all, every item fails with one fixed hint.
N=3
fail_all() {
  i=1
  while [ "$i" -le "$N" ]; do
    echo "FAIL $i the check could not run on the lab machine (the disk may be full); free space with rm, then run the check again"
    i=$((i + 1))
  done
  exit 1
}
reader=$(cat <<'READER'
f=/home/student/big.csv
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
import sys

NAME = "big.csv"
TOTAL = 3
SELF = "~/" + NAME
PRISTINE = "/var/lib/lf-python5/sales.csv"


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
        "big": SELF + " is larger than 1 MB; it should hold only the header and the big rows",
    }.get(
        status,
        "the file " + SELF + " does not exist; write the rows into it from your Python script, for example with open(\"" + NAME + "\", \"w\", newline=\"\")",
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


def parse(text):
    return [r for r in csv.reader(io.StringIO(text, newline="")) if r]


def run():
    status, body = load()
    if not status:
        return ["the check could not look at " + SELF + " just now; run the check again"]
    if status != "ok":
        return [status_hint(status)]
    res = [None]
    try:
        with open(PRISTINE, encoding="utf-8", newline="") as fh:
            src = parse(fh.read())
        header, data = src[0], src[1:]
        expected = [r for r in data if float(r[1]) > 100]
    except (OSError, ValueError, IndexError):
        return res + ["the starting file sales.csv of this task is missing on the lab machine; use Restart task to set it up again"]
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return res + [SELF + " is not valid UTF-8 text; write it again with the csv module"]
    if not text.strip():
        return res + [SELF + " is empty; its first line should be the header of sales.csv (a file opened with \"w\" and never written to stays empty)"]
    if text.startswith("﻿"):
        return res + [SELF + " starts with a hidden byte order mark character; write it again as plain UTF-8 text"]
    try:
        rows = parse(text)
    except csv.Error:
        return res + [SELF + " cannot be read as CSV (an unclosed quote or a hidden character); write it again with csv.writer"]
    if not rows or rows[0] != header:
        return res + ["the first line of " + SELF + " is not the header of sales.csv; it should be exactly " + ",".join(header) + " before the rows"]
    res.append(None)
    got = rows[1:]
    if len(got) != len(expected):
        side = "too many" if len(got) > len(expected) else "too few"
        return res + [
            SELF + " has %d data rows, which is %s; it should hold exactly the rows with an amount greater than 100 (a row with exactly 100 is not greater than 100, and a row whose product holds a comma must not be lost or split)" % (len(got), side)
        ]
    for i, (g, e) in enumerate(zip(got, expected), start=1):
        if g != e:
            return res + [
                "data row %d of %s is not the expected row; the big rows must come in the original order with every cell unchanged (do not reformat the amounts, and a cell with a comma in it needs its quotes, csv.writer adds them)" % (i, SELF)
            ]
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
