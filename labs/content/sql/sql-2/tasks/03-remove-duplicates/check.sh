#!/bin/sh
# Task 03-remove-duplicates: one row per person left in contacts
# The check reads a COPY of ~/shop.db (a regular file up to 1 MB, never a link, a FIFO or a folder), so a lock
# or a half written file cannot hang it, and it never changes the database. Every sqlite3 and python3 call has a
# time bound and its output is capped. The original data is kept in a root-owned temp folder, because the student
# may have changed shop.db to fit an answer. The student's files are read with a size cap and never run.
# Hints never contain student text.
w=$(mktemp -d /tmp/lf-check.XXXXXX) || exit 1
trap 'rm -rf "$w"' EXIT
cat >"$w/ref.sql" <<'REF_EOF'
CREATE TABLE contacts (id INTEGER PRIMARY KEY, name TEXT, email TEXT);
INSERT INTO contacts VALUES (1, 'Dana Levi', 'dana@example.com'), (2, 'Dana Levi', 'Dana@Example.com'), (3, 'Omer Katz', 'omer@example.com'), (4, 'Omer Katz', '  omer@example.com '), (5, 'Noa Bar', 'noa@example.com'), (6, 'Yael Adler', 'yael@example.com'), (7, 'Yael Adler', 'YAEL@EXAMPLE.COM'), (8, 'Ron Shani', 'ron@example.com'), (9, 'Lior Peretz', 'lior@example.com'), (10, 'Lior Peretz', 'lior@example.com'), (11, 'Tal Mizrahi', 'tal@example.com');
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
c=$(num "SELECT COUNT(*) FROM contacts;")
if [ "$c" = 7 ]; then
  pass 1
elif [ -n "$c" ]; then
  fail 1 "contacts has $c rows, it needs exactly 7: 11 rows hold 7 people, so 4 rows are copies and must go (an open transaction is not saved: COMMIT; in the sqlite3 shell after BEGIN, or commit() in python)"
else
  fail 1 "the table contacts cannot be read in ~/shop.db; restart the task to get it back"
fi
d=$(num "SELECT COUNT(*) - COUNT(DISTINCT LOWER(TRIM(email))) FROM contacts;")
u=$(num "SELECT COUNT(DISTINCT LOWER(TRIM(email))) FROM contacts;")
if [ "$d" = 0 ] && [ "$u" = 7 ]; then
  pass 2
elif [ -n "$d" ] && [ "$d" != 0 ]; then
  fail 2 "$d row(s) repeat a person that is already there: two emails are the same person when they are equal after LOWER(TRIM(email)), so group by that, not by the plain email"
else
  fail 2 "a person is gone completely (fewer than 7 different emails); remove only the copies and keep one row for each person"
fi
if [ "$(q "SELECT group_concat(id || ':' || name, ',') FROM (SELECT id, name FROM contacts ORDER BY id);")" = "$(r "SELECT group_concat(id || ':' || name, ',') FROM (SELECT id, name FROM contacts WHERE id IN (1, 3, 5, 6, 8, 9, 11) ORDER BY id);")" ] && [ "$c" = 7 ]; then
  pass 3
else
  fail 3 "the rows left must be the first row of each person, the one with the lowest id: ids 1, 3, 5, 6, 8, 9 and 11, with their names as they were (delete the copies, do not edit the names)"
fi
exit $rc
