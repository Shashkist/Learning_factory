#!/bin/sh
# Task 03-remove-duplicates: rebuild ~/shop.db from nothing (made-up data) and remove the files the student writes.
# Everything runs as student. A normal database is rebuilt IN PLACE (sqlite .restore), so a sqlite3 shell the student keeps
# open still sees the fresh data; a symlink, a FIFO, a folder, a corrupt or a locked file is replaced, never written through.
sql=$(cat <<'SQL_EOF'
CREATE TABLE contacts (id INTEGER PRIMARY KEY, name TEXT, email TEXT);
INSERT INTO contacts VALUES (1, 'Dana Levi', 'dana@example.com'), (2, 'Dana Levi', 'Dana@Example.com'), (3, 'Omer Katz', 'omer@example.com'), (4, 'Omer Katz', '  omer@example.com '), (5, 'Noa Bar', 'noa@example.com'), (6, 'Yael Adler', 'yael@example.com'), (7, 'Yael Adler', 'YAEL@EXAMPLE.COM'), (8, 'Ron Shani', 'ron@example.com'), (9, 'Lior Peretz', 'lior@example.com'), (10, 'Lior Peretz', 'lior@example.com'), (11, 'Tal Mizrahi', 'tal@example.com');
SQL_EOF
)
su student -s /bin/sh -c '
set -e
chmod u+rwx /home/student 2>/dev/null || true
cd /home/student
t=$(mktemp -d /tmp/lf-setup.XXXXXX)
trap "rm -rf $t" EXIT
printf "%s\n" "$1" | timeout 20 sqlite3 -init /dev/null "$t/f.db"
for p in shop.db shop.db-journal shop.db-wal shop.db-shm; do
  if [ -d "$p" ] && [ ! -h "$p" ]; then chmod -R u+rwX "$p" 2>/dev/null || true; fi
done
rm -rf
done_in_place=0
if [ -f shop.db ] && [ ! -h shop.db ] && [ -r shop.db ] && [ -w shop.db ]; then
  if timeout 10 sqlite3 -init /dev/null shop.db ".timeout 2000" ".restore $t/f.db" </dev/null >/dev/null 2>&1; then done_in_place=1; fi
fi
if [ "$done_in_place" = 1 ]; then
  mode=$(timeout 5 sqlite3 -init /dev/null shop.db "PRAGMA journal_mode=DELETE;" </dev/null 2>/dev/null || true)
  if [ "$mode" = delete ]; then rm -f shop.db-journal shop.db-wal shop.db-shm; fi
else
  for fd in /proc/[0-9]*/fd/*; do
    case $(readlink "$fd" 2>/dev/null) in /home/student/shop.db) ;; *) continue ;; esac
    pid=${fd#/proc/}; pid=${pid%%/*}
    [ "$pid" != "$$" ] || continue
    [ "$(stat -c %U /proc/$pid 2>/dev/null)" = student ] || continue
    kill -9 "$pid" 2>/dev/null && echo "setup: closed an open sqlite3 shell on ~/shop.db; reopen it with: sqlite3 ~/shop.db"
  done
  rm -rf shop.db shop.db-journal shop.db-wal shop.db-shm
  cp "$t/f.db" shop.db
fi
' sh "$sql" </dev/null
exit $?
