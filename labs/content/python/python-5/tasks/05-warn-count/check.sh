#!/bin/sh
# Task 05-warn-count: ~/warn-count.txt holds how many lines of log.txt contain WARN.
# Root decides (D52, D191). Only a small student-side reader runs as student: it looks at the file
# type (a link, a FIFO, a folder or an unreadable file is refused before any read) and copies at
# most 1 MB of the file into a pipe (the cap is inside `head`, so a huge file or a
# /dev/zero link never fills memory). Root then compares with the pristine log.txt that setup kept
# where only root can write. Nothing of the student's home is run or imported, nothing is written
# there, and the student's text is never printed: every hint is made of fixed words and numbers.
# The text above describes the answer file items only: they are the function below (a subshell,
# so its exits stay inside it), they run no student code. The script items come after it.
answer_file_items() (
cd / || exit 1
# Root writes nothing to disk: the reader's output goes through a pipe and the checker script lives
# in a shell variable, so a student who fills /tmp or the disk cannot make the check go silent. If
# the checker cannot run at all, every item fails with one fixed hint.
N=5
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
)

# Items 4 and 5 (D219, D191): the script ~/warn_count.py runs as the student on a hidden log.txt. The answer
# file items above are judged first, from the state before any student code runs, so a script that
# fixes ~/warn-count.txt as a side effect cannot make this run pass. When they fail, the script items are not
# looked at. Otherwise a student-side runner (sh as student, never root) looks at the script file (a
# link, a FIFO, a folder or an unreadable file is refused), copies it into a new private scratch
# folder made by the student (root cannot chown or read a student folder, so everything inside is
# done by the student), writes the hidden log.txt there and runs `python3` on the copy with the
# scratch folder as cwd and HOME, stdin from /dev/null, `ulimit -v` and `timeout`. Its answer is
# the file it wrote (warn-count.txt), else what it printed. The runner removes the scratch folder when it
# ends; it prints a status word and the answer into a pipe, and root judges it with the hidden data
# only root holds. The student's text (output, error messages) is never printed: every hint is
# fixed words.
old_out=$(answer_file_items)
old_rc=$?
printf '%s\n' "$old_out"
[ "$(printf '%s\n' "$old_out" | grep -c -E '^(PASS|FAIL) ')" -le 3 ] || exit 1
if [ "$old_rc" -ne 0 ]; then
  first=$(printf '%s\n' "$old_out" | sed -n 's/^FAIL \([0-9]*\) .*/\1/p' | head -n 1)
  echo "FAIL 4 ~/warn_count.py cannot be checked yet; fix item $first first"
  echo "FAIL 5 ~/warn_count.py cannot be checked yet; fix item $first first"
  exit 1
fi
HIDDEN=$(cat <<'HID'
2024-06-11 14:00:02 INFO job runner started
2024-06-11 14:00:05 INFO queue is empty
2024-06-11 14:00:19 WARN clock drift of 40 ms
2024-06-11 14:01:03 INFO job 101 queued
2024-06-11 14:01:30 ERROR job 101 failed, exit code 2
2024-06-11 14:02:11 WARN job 101 retry WARN backoff 5 s
2024-06-11 14:02:40 INFO job 101 finished
2024-06-11 14:03:08 INFO job 102 queued
2024-06-11 14:03:55 WARNING license ends in 5 days
2024-06-11 14:04:20 INFO operator reminder: warn the team before a restart
2024-06-11 14:05:02 INFO job 102 finished
2024-06-11 14:05:47 ERROR cannot open /var/spool/jobs
2024-06-11 14:06:15 WARN spool folder at 91 percent
2024-06-11 14:07:01 INFO job 103 queued
2024-06-11 14:07:44 INFO the warn threshold is 80 percent
2024-06-11 14:08:30 INFO job 103 finished
2024-06-11 14:09:12 WARN worker 3 is slow
2024-06-11 14:10:00 INFO job 104 queued
2024-06-11 14:10:41 INFO job 104 finished
2024-06-11 14:11:22 ERROR worker 3 stopped
2024-06-11 14:12:05 WARN worker 3 restarted
2024-06-11 14:12:50 INFO job runner stopped
HID
) || exit 1
export HIDDEN
runner=$(cat <<'RUN'
S=/home/student/warn_count.py
if [ -L "$S" ]; then echo link
elif [ -d "$S" ]; then echo folder
elif [ ! -e "$S" ]; then echo missing
elif [ ! -f "$S" ]; then echo special
elif [ ! -r "$S" ]; then echo unreadable
else
  d=$(mktemp -d 2>/dev/null) || { echo scratch; exit 0; }
  trap 'chmod -R u+rwx "$d" 2>/dev/null; rm -rf -- "$d"' EXIT
  chmod 700 "$d" && timeout -k 1 5 head -c 100000 "$S" > "$d/warn_count.py" 2>/dev/null \
    && printf '%s\n' "$HIDDEN" > "$d/log.txt" || { echo scratch; exit 0; }
  HOME=$d
  export HOME
  (
    cd "$d" || exit 1
    ulimit -v 98304
    ulimit -f 2048
    timeout -k 1 10 python3 -B warn_count.py </dev/null >out.txt 2>/dev/null
  )
  rc=$?
  if [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; then echo timeout
  elif [ "$rc" -ne 0 ]; then echo crash
  else
    echo ok
    if [ -f "$d/warn-count.txt" ]; then timeout -k 1 5 head -c 1048577 "$d/warn-count.txt" 2>/dev/null
    else timeout -k 1 5 head -c 1048577 "$d/out.txt" 2>/dev/null; fi
  fi
fi
RUN
) || exit 1
judge=$(cat <<'PY'
import os
import re
import sys

SELF = "~/warn_count.py"
HIDDEN = os.environ.get("HIDDEN", "")


def right(body):
    text = body.strip(b" \t\r\n")
    return re.fullmatch(rb"[0-9]{1,9}", text) is not None and int(text) == sum("WARN" in ln for ln in HIDDEN.splitlines())


data = sys.stdin.buffer.read(1048576 + 4096)
status, _, body = data.partition(b"\n")
status = status.decode("ascii", "replace").strip()
missing = {
    "link": " is a link to another file; delete it with rm " + SELF + " and write the script as a real file",
    "folder": " is a folder, not a file; delete it with rm -r " + SELF + " and write the script as a file",
    "special": " is not a regular file (it is a pipe or a device); delete it with rm " + SELF + " and write a regular file",
    "unreadable": " exists but you cannot read it; make it readable with chmod 644 " + SELF,
    "missing": " does not exist; write your script in that file, for example with nano " + SELF + ", and run it with python3 warn_count.py",
}
if status in missing:
    print("FAIL 4 " + SELF + missing[status])
    print("FAIL 5 " + SELF + " cannot be checked yet; fix item 4 first")
    sys.exit(1)
if not status:
    print("FAIL 4 the check could not look at " + SELF + " just now; run the check again")
    print("FAIL 5 " + SELF + " cannot be checked yet; fix item 4 first")
    sys.exit(1)
print("PASS 4")
if status == "ok":
    try:
        ok = right(body)
    except Exception:
        ok = False
    if ok:
        print("PASS 5")
        sys.exit(0)
    if not body.strip():
        hint = "your script wrote no answer on the hidden input; it should write warn-count.txt in its own folder, for example with open(\"warn-count.txt\", \"w\"), or print the answer"
    else:
        hint = "the script gave a wrong answer on another log.txt; it must read log.txt by its plain file name (not by a /home/student path) and work the answer out from the data it reads, not from the values you saw"
elif status == "timeout":
    hint = "your script timed out: it ran for more than 10 seconds on the hidden input; look for a loop that never ends, or for code that waits for the keyboard"
elif status == "crash":
    hint = "your script crashed with an error on the hidden input (or ended with an exit code other than 0); run it yourself in the home folder to see the message"
else:
    hint = "the check could not prepare its scratch folder for your script (the disk may be full); free space with rm, then run the check again"
print("FAIL 5 " + hint)
sys.exit(1)
PY
) || exit 1
printf '%s\n' "$runner" | su student -s /bin/sh -c '/bin/sh -s' 2>/dev/null | python3 -I -c "$judge"
exit $?
