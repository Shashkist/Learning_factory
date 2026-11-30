#!/bin/sh
# Task 04-empty-to-null: empty strings in answers turned into NULL
# The check reads a COPY of ~/shop.db (a regular file up to 1 MB, never a link, a FIFO or a folder), so a lock
# or a half written file cannot hang it, and it never changes the database. Every sqlite3 and python3 call has a
# time bound and its output is capped. The original data is kept in a root-owned temp folder, because the student
# may have changed shop.db to fit an answer. The student's files are read with a size cap and never run.
# Hints never contain student text.
w=$(mktemp -d /tmp/lf-check.XXXXXX) || exit 1
trap 'rm -rf "$w"' EXIT
cat >"$w/ref.sql" <<'REF_EOF'
CREATE TABLE answers (id INTEGER PRIMARY KEY, name TEXT, color TEXT, comment TEXT);
INSERT INTO answers VALUES (1, 'Dana', 'blue', 'nice'), (2, 'Omer', '', 'ok'), (3, 'Noa', 'green', ''), (4, 'Yael', '', 'late'), (5, 'Ron', 'red', 'fine'), (6, 'Lior', '', ''), (7, 'Tal', 'blue', 'good'), (8, 'Maya', 'green', 'great'), (9, 'Gil', NULL, 'fast');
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
n=$(num "SELECT COUNT(*) FROM answers;")
e=$(num "SELECT COUNT(*) FROM answers WHERE color = '' OR comment = '';")
if [ "$e" = 0 ] && [ -n "$n" ] && [ "$n" != 0 ]; then
  pass 1
elif [ -n "$e" ] && [ "$e" != 0 ]; then
  fail 1 "$e row(s) of answers still hold an empty string in color or comment; turn each one into NULL, for example with NULLIF(color, '') or UPDATE ... SET color = NULL WHERE color = ''; do both columns"
else
  fail 1 "the table answers is empty or cannot be read in ~/shop.db; restart the task to get the rows back"
fi
k=$(num "SELECT (SELECT COUNT(*) FROM answers WHERE id IN (2, 4, 6) AND color IS NULL) + (SELECT COUNT(*) FROM answers WHERE id IN (3, 6) AND comment IS NULL);")
if [ "$k" = 5 ]; then
  pass 2
else
  fail 2 "the 5 empty values (color of ids 2, 4, 6 and comment of ids 3, 6) must become real NULL, so that IS NULL is true; the text NULL, none or a space is not NULL (an open transaction is not saved: COMMIT; in the sqlite3 shell after BEGIN, or commit() in python)"
fi
if [ -n "$n" ] && [ "$(q "SELECT quote(id), quote(name), quote(color), quote(comment) FROM answers ORDER BY id;")" = "$(r "SELECT quote(id), quote(name), quote(NULLIF(color, '')), quote(NULLIF(comment, '')) FROM answers ORDER BY id;")" ]; then
  pass 3
else
  fail 3 "something else changed: only the empty strings become NULL; the NULL of id 9, every other value and all 9 rows must stay as they were (restart the task to get the data back)"
fi
exit $rc
