#!/bin/sh
# Task 05-trim-spaces: spaces trimmed in visitors
# The check reads a COPY of ~/shop.db (a regular file up to 1 MB, never a link, a FIFO or a folder), so a lock
# or a half written file cannot hang it, and it never changes the database. Every sqlite3 and python3 call has a
# time bound and its output is capped. The original data is kept in a root-owned temp folder, because the student
# may have changed shop.db to fit an answer. The student's files are read with a size cap and never run.
# Hints never contain student text.
w=$(mktemp -d /tmp/lf-check.XXXXXX) || exit 1
trap 'rm -rf "$w"' EXIT
cat >"$w/ref.sql" <<'REF_EOF'
CREATE TABLE visitors (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
INSERT INTO visitors VALUES (1, '  Dana ', 'Haifa'), (2, 'Omer', '  Eilat'), (3, ' Noa', 'Haifa '), (4, 'Yael', 'Eilat'), (5, 'Ron  ', '  Jerusalem  '), (6, 'Lior Peretz', 'Haifa'), (7, 'Tal', 'Eilat '), (8, ' Maya Cohen ', 'Haifa');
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
if [ "$have" != 1 ]; then
  fail 1 "$NODB"; fail 2 "$NODB"; fail 3 "$NODB"
  exit 1
fi
n=$(num "SELECT COUNT(*) FROM visitors;")
a=$(num "SELECT COUNT(*) FROM visitors WHERE name <> TRIM(name);")
if [ "$a" = 0 ] && [ -n "$n" ] && [ "$n" != 0 ]; then
  pass 1
elif [ -n "$a" ] && [ "$a" != 0 ]; then
  fail 1 "$a name(s) in visitors still have a space at the start or at the end; TRIM(name) removes the spaces from both ends of every row (an open transaction is not saved: COMMIT; in the sqlite3 shell after BEGIN, or commit() in python)"
else
  fail 1 "the table visitors is empty or cannot be read in ~/shop.db; restart the task to get the rows back"
fi
b=$(num "SELECT COUNT(*) FROM visitors WHERE city <> TRIM(city);")
if [ "$b" = 0 ] && [ -n "$n" ] && [ "$n" != 0 ]; then
  pass 2
elif [ -n "$b" ] && [ "$b" != 0 ]; then
  fail 2 "$b city value(s) in visitors still have a space at the start or at the end; clean the column city as well as name, in every row"
else
  fail 2 "the table visitors is empty or cannot be read in ~/shop.db; restart the task to get the rows back"
fi
if [ -n "$n" ] && [ "$(q "SELECT quote(id), quote(name), quote(city) FROM visitors ORDER BY id;")" = "$(r "SELECT quote(id), quote(TRIM(name)), quote(TRIM(city)) FROM visitors ORDER BY id;")" ]; then
  pass 3
else
  fail 3 "the rows must stay: 8 rows, the same ids, and only the spaces at the two ends are removed; the spaces inside a name stay (Lior Peretz), so do not use REPLACE; restart the task to get the data back"
fi
exit $rc
