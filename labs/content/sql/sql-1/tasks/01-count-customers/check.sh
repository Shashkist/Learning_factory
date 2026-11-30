#!/bin/sh
# Task 01-count-customers: count the customers into ~/count.txt
# The check reads a COPY of ~/shop.db (a regular file up to 1 MB, never a link, a FIFO or a folder), so a lock
# or a half written file cannot hang it, and it never changes the database. Every sqlite3 call has a time bound
# and its output is capped inside the pipe. The original data is kept in a root-owned temp folder, because the
# student may have changed shop.db to fit an answer. Hints never contain student text.
w=$(mktemp -d /tmp/lf-check.XXXXXX) || exit 1
trap 'rm -rf "$w"' EXIT
cat >"$w/ref.sql" <<'REF_EOF'
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
INSERT INTO customers VALUES (1, 'customer-01', 'Haifa'), (2, 'customer-02', 'Haifa'), (3, 'customer-03', 'Haifa'), (4, 'customer-04', 'Eilat'), (5, 'customer-05', 'Eilat'), (6, 'customer-06', 'Jerusalem'), (7, 'customer-07', 'Jerusalem'), (8, 'customer-08', 'Jerusalem'), (9, 'customer-09', 'Netanya'), (10, 'customer-10', 'Netanya'), (11, 'customer-11', 'Ashdod'), (12, 'customer-12', 'Ashdod');
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL);
INSERT INTO products VALUES (1, 'pen', 3.5), (2, 'notebook', 12.0), (3, 'stapler', 18.5), (4, 'ruler', 7.25), (5, 'backpack', 89.9), (6, 'lamp', 50.0), (7, 'mug', 24.0), (8, 'headset', 120.0), (9, 'calculator', 45.0), (10, 'scissors', 15.75);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, product_id INTEGER, quantity INTEGER);
INSERT INTO orders VALUES (1, 1, 1, 2), (2, 1, 5, 1), (3, 2, 2, 3), (4, 3, 4, 1), (5, 3, 7, 2), (6, 4, 3, 1), (7, 4, 9, 2), (8, 5, 6, 1), (9, 5, 1, 4), (10, 6, 8, 1), (11, 7, 2, 2), (12, 8, 10, 3), (13, 8, 1, 1), (14, 9, 4, 2), (15, 10, 7, 1), (16, 10, 2, 5), (17, 11, 5, 1), (18, 11, 3, 2), (19, 12, 9, 1), (20, 12, 10, 2);
REF_EOF
timeout 10 sqlite3 "$w/ref.db" <"$w/ref.sql" || exit 1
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
q() { [ "$have" = 1 ] || return 0; timeout 5 sqlite3 -readonly -batch "$w/s.db" "$1" 2>/dev/null </dev/null | head -c 4000; }
# r QUERY: the same on the original data
r() { timeout 5 sqlite3 -readonly -batch "$w/ref.db" "$1" 2>/dev/null </dev/null | head -c 4000; }
# same QUERY: the student's copy gives the rows of the original data
same() { [ "$have" = 1 ] || return 1; a=$(q "$1"); [ -n "$a" ] && [ "$a" = "$(r "$1")" ]; }
DQ="SELECT 'c', id, name, city FROM customers ORDER BY id; SELECT 'p', id, name, price FROM products ORDER BY id; SELECT 'o', id, customer_id, product_id, quantity FROM orders ORDER BY id;"
NODB="~/shop.db is missing or is not a normal database file (not a link, not a folder, not a huge file); restart the task to get it back"
DATAMSG="the data of shop.db changed: customers, products and orders must stay as they were, so do not delete or edit rows to fit an answer; restart the task to get the data back"
f=/home/student/count.txt
fok=0
if [ -f "$f" ] && [ ! -h "$f" ]; then fok=1; fi
if [ "$fok" = 1 ]; then pass 1; else fail 1 "the file ~/count.txt does not exist (or is not a normal file); write the result of your query into it, for example with > ~/count.txt"; fi
if [ "$fok" != 1 ]; then
  fail 2 "there is no ~/count.txt yet; fix the first item"
else
  v=$(timeout 5 head -c 200 "$f" 2>/dev/null | tr '\r\n\t' '   ' | sed 's/^ *//;s/ *$//')
  if [ "$v" = 12 ]; then
    pass 2
  elif [ -z "$v" ]; then
    fail 2 "~/count.txt is empty; the query SELECT COUNT(*) FROM customers; counts the customers, send its result to the file"
  elif printf '%s' "$v" | grep -Eq '^[0-9]+$'; then
    fail 2 "~/count.txt holds a number, but not the number of customers; count the rows of the customers table (not orders, products or cities)"
  else
    fail 2 "~/count.txt must hold only the number, nothing else: not a sentence and not the query itself, but the result of SELECT COUNT(*) FROM customers;"
  fi
fi
if same "$DQ"; then pass 3; elif [ "$have" = 1 ]; then fail 3 "$DATAMSG"; else fail 3 "$NODB"; fi
exit $rc
