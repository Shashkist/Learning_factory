#!/bin/sh
# Task 06-export-clean-csv: the clean CSV in ~/clean.csv
# The check reads a COPY of ~/shop.db (a regular file up to 1 MB, never a link, a FIFO or a folder), so a lock
# or a half written file cannot hang it, and it never changes the database. Every sqlite3 and python3 call has a
# time bound and its output is capped. The original data is kept in a root-owned temp folder, because the student
# may have changed shop.db to fit an answer. The student's files are read with a size cap and never run.
# Hints never contain student text.
w=$(mktemp -d /tmp/lf-check.XXXXXX) || exit 1
trap 'rm -rf "$w"' EXIT
cat >"$w/ref.sql" <<'REF_EOF'
CREATE TABLE signups (id INTEGER PRIMARY KEY, name TEXT, email TEXT, city TEXT);
INSERT INTO signups VALUES (1, ' Dana Levi ', 'Dana@Example.com', 'Haifa'), (2, 'Omer Katz', 'omer@example.com', ''), (3, 'Dana Levi', 'dana@example.com ', 'Haifa'), (4, 'Noa Bar', 'noa@example.com', ' Eilat'), (5, 'Cohen, Maya', 'maya@example.com', 'Jerusalem'), (6, 'Ron Shani', ' RON@example.com', 'Eilat'), (7, 'Omer Katz', 'OMER@example.com', NULL);
REF_EOF
timeout 10 sqlite3 -init /dev/null "$w/ref.db" <"$w/ref.sql" || exit 1
db=/home/student/shop.db
have=0
if [ -f "$db" ] && [ ! -h "$db" ]; then
  sz=$(stat -c %s "$db" 2>/dev/null)
  case $sz in ''|*[!0-9]*) sz=99999999 ;; esac
  if [ "$sz" -le 1048576 ] && timeout 5 head -c 1048576 "$db" >"$w/s.db" 2>/dev/null; then
    have=1
    for x in -wal -shm; do
      if [ -f "$db$x" ] && [ ! -h "$db$x" ]; then timeout 5 head -c 1048576 "$db$x" >"$w/s.db$x" 2>/dev/null || true; fi
    done
  fi
fi
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s ' "$1"; printf '%s' "$2" | tr -cd '[:print:]' | head -c 280; printf '\n'; rc=1; }
# q QUERY: the rows of a query on the student's copy (empty when it cannot be read)
q() { [ "$have" = 1 ] || return 0; timeout 5 sqlite3 -init /dev/null -readonly -batch "$w/s.db" "$1" 2>/dev/null </dev/null | head -c 4000; }
# r QUERY: the same on the original data
r() { timeout 5 sqlite3 -init /dev/null -readonly -batch "$w/ref.db" "$1" 2>/dev/null </dev/null | head -c 4000; }
# same QUERY: the student's copy gives the rows of the original data
same() { [ "$have" = 1 ] || return 1; a=$(q "$1"); [ -n "$a" ] && [ "$a" = "$(r "$1")" ]; }
# num QUERY: one number from the student's copy (empty when it cannot be read)
num() { q "$1" | tr -cd '0-9' | head -c 8; }
NODB="~/shop.db is missing or is not a normal database file (not a link, not a folder, not a huge file); restart the task to get it back"
f=/home/student/clean.csv
fok=0
if [ -f "$f" ] && [ ! -h "$f" ]; then fok=1; timeout 5 head -c 100000 "$f" >"$w/in.txt" 2>/dev/null || : >"$w/in.txt"; fi

if [ "$fok" = 1 ]; then pass 1; else fail 1 "the file ~/clean.csv does not exist (or is not a normal file); write the cleaned rows into it, for example with sqlite3 -header -csv ... > ~/clean.csv"; fi
if [ "$fok" != 1 ]; then
  fail 2 "there is no ~/clean.csv yet; fix the first item"
  fail 3 "there is no ~/clean.csv yet; fix the first item"
else
  cat >"$w/p.py" <<'PY_EOF'
import csv, io, sys
text = sys.stdin.buffer.read(100000).decode("utf-8", "replace")
EXP = {('2', 'Omer Katz', 'omer@example.com', ''), ('5', 'Cohen, Maya', 'maya@example.com', 'Jerusalem'), ('4', 'Noa Bar', 'noa@example.com', 'Eilat'), ('6', 'Ron Shani', 'ron@example.com', 'Eilat'), ('1', 'Dana Levi', 'dana@example.com', 'Haifa')}
try:
    rows = [r for r in csv.reader(io.StringIO(text, newline="")) if r]
except Exception:
    rows = []
head = 1 if rows and rows[0] == ["id", "name", "email", "city"] else 0
data = [tuple(r) for r in rows[1:]]
wide = sum(1 for r in data if len(r) != 4)
dup = len(data) - len(set(data))
print(head, len(data), wide, dup, len(set(data) & EXP))
PY_EOF
  res=$(timeout 10 python3 -I "$w/p.py" <"$w/in.txt" 2>/dev/null | head -c 100 | tr -cd '0-9 ')
  set -- $res
  head=${1:-0}; n=${2:-x}; wide=${3:-0}; dup=${4:-0}; good=${5:-0}
  if [ "$head" = 1 ]; then
    pass 2
  else
    fail 2 "the first line of ~/clean.csv must be exactly the header id,name,email,city: separated by commas, in this order (sqlite3: -header with -csv)"
  fi
  if [ "$head" != 1 ]; then
    fail 3 "fix the header line first, then the rows are compared"
  elif [ "$wide" != 0 ]; then
    fail 3 "$wide row(s) do not have 4 fields: a value with a comma, like Cohen, Maya, must be in double quotes (sqlite3 -csv does it for you); write the header and then one row for each person"
  elif [ "$n" = 5 ] && [ "$dup" = 0 ] && [ "$good" = 5 ]; then
    pass 3
  elif [ "$n" != 5 ]; then
    fail 3 "~/clean.csv has ${n:-no} data rows, 5 are expected: one row for each person; the copies (the same email ignoring case and spaces) go, the row with the lowest id stays"
  else
    fail 3 "some rows are not clean: name, email and city need TRIM, the email needs LOWER too, an empty city stays an empty field, and each person keeps the row with the lowest id"
  fi
fi
if [ "$have" != 1 ]; then
  fail 4 "$NODB"
else
  cols=$(q "SELECT group_concat(name, ',') FROM (SELECT name FROM pragma_table_info('signups') ORDER BY cid);" | head -c 40)
  m=$(num "SELECT COUNT(*) FROM signups;")
  if [ "$cols" = "id,name,email,city" ] && [ -n "$m" ] && [ "$m" -ge 5 ]; then
    pass 4
  else
    fail 4 "the table signups must still be in ~/shop.db with its columns id, name, email and city and its people; export the clean rows, do not drop or empty the table (restart the task to get it back)"
  fi
fi
exit $rc
