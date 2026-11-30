#!/bin/sh
# Task 08-join-trap: rebuild ~/shop.db from nothing (made-up data) and remove the files the student writes.
# Everything runs as student. A normal database is rebuilt IN PLACE (sqlite .restore), so a sqlite3 shell the student keeps
# open still sees the fresh data; a symlink, a FIFO, a folder, a corrupt or a locked file is replaced, never written through.
sql=$(cat <<'SQL_EOF'
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
INSERT INTO customers VALUES (1, 'customer-01', 'Haifa'), (2, 'customer-02', 'Haifa'), (3, 'customer-03', 'Eilat'), (4, 'customer-04', 'Eilat'), (5, 'customer-05', 'Jerusalem'), (6, 'customer-06', 'Jerusalem'), (7, 'customer-07', 'Haifa'), (8, 'customer-08', 'Eilat');
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, total REAL);
INSERT INTO orders VALUES (1, 1, 120.0), (2, 1, 45.5), (3, 2, 80.0), (4, 4, 19.9), (5, 4, 230.0), (6, 5, 60.25), (7, 7, 15.0), (8, 7, 99.5), (9, 2, 310.0), (10, 5, 42.0);
CREATE TABLE items (id INTEGER PRIMARY KEY, order_id INTEGER, product TEXT, qty INTEGER);
INSERT INTO items VALUES (1, 1, 'pen', 2), (2, 1, 'notebook', 1), (3, 1, 'mug', 1), (4, 2, 'lamp', 1), (5, 2, 'pen', 3), (6, 3, 'ruler', 2), (7, 5, 'stapler', 1), (8, 5, 'pen', 1), (9, 6, 'mug', 2), (10, 8, 'lamp', 1);
SQL_EOF
)
su student -s /bin/sh -c '
set -e
chmod u+rwx /home/student 2>/dev/null || true
cd /home/student
t=$(mktemp -d /tmp/lf-setup.XXXXXX)
trap "rm -rf $t" EXIT
printf "%s\n" "$1" | timeout 20 sqlite3 -init /dev/null "$t/f.db"
for p in shop.db shop.db-journal shop.db-wal shop.db-shm revenue.txt; do
  if [ -d "$p" ] && [ ! -h "$p" ]; then chmod -R u+rwX "$p" 2>/dev/null || true; fi
done
rm -rf revenue.txt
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
