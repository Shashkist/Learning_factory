#!/bin/sh
# Task 05-warn-count: ~/warn-count.txt holds how many lines of log.txt contain WARN.
# Root decides (D52, D191). Only a small student-side reader runs as student: it looks at the file
# type (a link, a FIFO, a folder or an unreadable file is refused before any read) and copies at
# most 1 MB of the file into a pipe (the cap is inside `head`, so a huge file or a
# /dev/zero link never fills memory). Root then compares with the pristine log.txt that setup kept
# where only root can write. Nothing of the student's home is run or imported, nothing is written
# there, and the student's text is never printed: every hint is made of fixed words and numbers.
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
f=/home/student/warn-count.txt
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
import re
import sys

NAME = "warn-count.txt"
TOTAL = 3
SELF = "~/" + NAME
PRISTINE = "/var/lib/lf-python5/log.txt"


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
        "big": SELF + " is larger than 1 MB; it should hold only the count",
    }.get(
        status,
        "the file " + SELF + " does not exist; write the count into it from your Python script, for example with open(\"" + NAME + "\", \"w\")",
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


def run():
    status, body = load()
    if not status:
        return ["the check could not look at " + SELF + " just now; run the check again"]
    if status != "ok":
        return [status_hint(status)]
    res = [None]
    text = body.strip(b" \t\r\n")
    if not text:
        return res + [SELF + " is empty; it should hold the count (a file opened with \"w\" and never written to stays empty)"]
    if b"\n" in text or b"\r" in text:
        return res + [SELF + " has more than one line; it should hold the count on one line and nothing else"]
    if re.search(rb"[^\x20-\x7e]", text):
        return res + [SELF + " contains hidden or non-ASCII characters; it should hold only the number"]
    if not re.fullmatch(rb"[0-9]{1,9}", text):
        return res + [SELF + " holds more than one whole number (a label, text around the number, a decimal point, a minus sign or several numbers); it should hold only the count, like 7"]
    res.append(None)
    try:
        with open(PRISTINE, "rb") as fh:
            lines = fh.read(1048576).decode("utf-8", "replace").splitlines()
    except OSError:
        return res + ["the starting file log.txt of this task is missing on the lab machine; use Restart task to set it up again"]
    want = sum(1 for ln in lines if "WARN" in ln)
    got = int(text)
    if got == want:
        return res + [None]
    side = "too high" if got > want else "too low"
    return res + [
        "the number in " + SELF + " is " + side + "; count the lines that contain the text WARN written in capital letters: a line counts once even if WARN is in it twice, WARNING counts, and warn in lower case does not"
    ]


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
