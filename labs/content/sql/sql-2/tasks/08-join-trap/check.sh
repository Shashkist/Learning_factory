#!/bin/sh
# Task 08-join-trap: the total value of the orders in ~/revenue.txt (the trap: a JOIN with items)
# The check reads a COPY of ~/shop.db (a regular file up to 1 MB, never a link, a FIFO or a folder), so a lock
# or a half written file cannot hang it, and it never changes the database. Every sqlite3 and python3 call has a
# time bound and its output is capped. The original data is kept in a root-owned temp folder, because the student
# may have changed shop.db to fit an answer. The student's files are read with a size cap and never run.
# Hints never contain student text.
w=$(mktemp -d /tmp/lf-check.XXXXXX) || exit 1
trap 'rm -rf "$w"' EXIT
cat >"$w/ref.sql" <<'REF_EOF'
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
INSERT INTO customers VALUES (1, 'customer-01', 'Haifa'), (2, 'customer-02', 'Haifa'), (3, 'customer-03', 'Eilat'), (4, 'customer-04', 'Eilat'), (5, 'customer-05', 'Jerusalem'), (6, 'customer-06', 'Jerusalem'), (7, 'customer-07', 'Haifa'), (8, 'customer-08', 'Eilat');
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, total REAL);
INSERT INTO orders VALUES (1, 1, 120.0), (2, 1, 45.5), (3, 2, 80.0), (4, 4, 19.9), (5, 4, 230.0), (6, 5, 60.25), (7, 7, 15.0), (8, 7, 99.5), (9, 2, 310.0), (10, 5, 42.0);
CREATE TABLE items (id INTEGER PRIMARY KEY, order_id INTEGER, product TEXT, qty INTEGER);
INSERT INTO items VALUES (1, 1, 'pen', 2), (2, 1, 'notebook', 1), (3, 1, 'mug', 1), (4, 2, 'lamp', 1), (5, 2, 'pen', 3), (6, 3, 'ruler', 2), (7, 5, 'stapler', 1), (8, 5, 'pen', 1), (9, 6, 'mug', 2), (10, 8, 'lamp', 1);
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
f=/home/student/revenue.txt
fok=0
if [ -f "$f" ] && [ ! -h "$f" ]; then fok=1; timeout 5 head -c 100000 "$f" >"$w/in.txt" 2>/dev/null || : >"$w/in.txt"; fi

if [ "$fok" = 1 ]; then pass 1; else fail 1 "the file ~/revenue.txt does not exist (or is not a normal file); write the number into it, for example with > ~/revenue.txt"; fi
if [ "$fok" != 1 ]; then
  fail 2 "there is no ~/revenue.txt yet; fix the first item"
else
  cat >"$w/p.py" <<'PY_EOF'
import re, sys
text = sys.stdin.buffer.read(100000).decode("utf-8", "replace")
toks = text.split()
if not toks:
    print("empty")
elif len(toks) != 1:
    print("multi")
elif not re.fullmatch(r"[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?", toks[0]):
    print("text")
else:
    d = float(toks[0]) - 1022.15
    if abs(d) < 0.01:
        print("ok")
    elif abs(d) < 1:
        print("close")
    elif d > 0:
        print("high")
    else:
        print("low")
PY_EOF
  res=$(timeout 10 python3 -I "$w/p.py" <"$w/in.txt" 2>/dev/null | head -c 20 | tr -cd 'a-z')
  case $res in
    ok) pass 2 ;;
    high) fail 2 "the total is too high: some orders were counted more than once. A JOIN with items repeats an order for each of its items, so the rows are multiplied; the total of all orders needs no JOIN with items" ;;
    low) fail 2 "the total is too low: orders are missing from the sum; add up the total of every order in orders, also the orders that have no items" ;;
    close) fail 2 "the total is close but not exact: do not round, keep the cents of the sum of orders.total" ;;
    multi) fail 2 "~/revenue.txt must hold one number only, the total value of all orders, not several numbers or words" ;;
    text) fail 2 "~/revenue.txt must hold the number only, for example 123.45, without words (not the query, not a sentence)" ;;
    empty) fail 2 "~/revenue.txt is empty; write the total value of all orders into it, the sum of orders.total" ;;
    *) fail 2 "~/revenue.txt could not be read; write the plain number of the total of all orders into it" ;;
  esac
fi
if same "SELECT 'c', id, name, city FROM customers ORDER BY id; SELECT 'o', id, customer_id, total FROM orders ORDER BY id; SELECT 'i', id, order_id, product, qty FROM items ORDER BY id;"; then pass 3; elif [ "$have" = 1 ]; then fail 3 "the data of shop.db changed: customers, orders and items must stay as they were, so do not delete or edit rows to fit an answer; restart the task to get the data back"; else fail 3 "$NODB"; fi
exit $rc
