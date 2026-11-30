#!/bin/sh
# Task 02-left-join-no-orders: the customers with no orders into ~/no_orders.txt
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
f=/home/student/no_orders.txt
fok=0
if [ -f "$f" ] && [ ! -h "$f" ]; then fok=1; timeout 5 head -c 100000 "$f" >"$w/in.txt" 2>/dev/null || : >"$w/in.txt"; fi

if [ "$fok" = 1 ]; then pass 1; else fail 1 "the file ~/no_orders.txt does not exist (or is not a normal file); write the result of your query into it, for example with > ~/no_orders.txt"; fi
if [ "$fok" != 1 ]; then
  fail 2 "there is no ~/no_orders.txt yet; fix the first item"
  fail 3 "there is no ~/no_orders.txt yet; fix the first item"
else
  cat >"$w/p.py" <<'PY_EOF'
import re, sys
from collections import Counter
text = sys.stdin.buffer.read(100000).decode("utf-8", "replace")
NUM = re.compile(r"[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?")
NAME = re.compile(r"customer-\d\d")


def is_num(t):
    return NUM.fullmatch(t) is not None


def lines_of(text):
    out = []
    for ln in text.splitlines()[:2000]:
        ln = re.sub("[─-╿]", "|", ln).replace("\\t", " ")
        if not ln.strip() or re.fullmatch(r"[-+|=: \t]*", ln):
            continue
        keyed = ":" in ln or "=" in ln
        ln = re.sub(r"[\"'()\[\]{}]", " ", ln)
        toks = [t for t in re.split(r"[|,;\t :=]+", ln) if t]
        if keyed:
            toks = [t for t in toks if not re.fullmatch(r"[A-Za-z_]+", t)]
        out.append(toks)
    return out

EXP = {'customer-06', 'customer-03', 'customer-08'}
lines = lines_of(text)
if lines and not any(NAME.fullmatch(t) for t in lines[0]):
    lines = lines[1:]
names = Counter()
bad = 0
for toks in lines:
    found = [t for t in toks if NAME.fullmatch(t)]
    if len(found) == 1:
        names[found[0]] += 1
    else:
        bad += 1
dup = sum(c - 1 for c in names.values())
print(len(lines), bad, dup, 1 if set(names) == EXP else 0)
PY_EOF
  res=$(timeout 10 python3 -I "$w/p.py" <"$w/in.txt" 2>/dev/null | head -c 100 | tr -cd '0-9 ')
  set -- $res
  n=${1:-x}; bad=${2:-x}; dup=${3:-x}; match=${4:-0}
  if [ "$n" = 3 ] && [ "$bad" = 0 ] && [ "$dup" = 0 ]; then
    pass 2
  elif [ "$n" = x ]; then
    fail 2 "~/no_orders.txt could not be read as lines of text; write the plain output of your query into it"
  elif [ "$bad" != 0 ]; then
    fail 2 "$bad line(s) of ~/no_orders.txt do not hold exactly one customer name (customer-NN); write the name of the customer, one per line, plus at most one header line"
  elif [ "$dup" != 0 ]; then
    fail 2 "a customer name is listed more than once in ~/no_orders.txt; every customer without orders needs exactly one line"
  else
    fail 2 "~/no_orders.txt has $n customer lines, 3 are expected: only the customers that have no order at all (LEFT JOIN, then keep the rows where the order is NULL)"
  fi
  if [ "$n" != 3 ] || [ "$bad" != 0 ] || [ "$dup" != 0 ]; then
    fail 3 "fix the lines first (3 customers, one per line), then the check compares the names"
  elif [ "$match" = 1 ]; then
    pass 3
  else
    fail 3 "these are not the customers without orders: LEFT JOIN orders to customers and keep the rows WHERE o.id IS NULL (the customers that have an order do not belong in the list)"
  fi
fi
if same "SELECT 'c', id, name, city FROM customers ORDER BY id; SELECT 'o', id, customer_id, total FROM orders ORDER BY id;"; then pass 4; elif [ "$have" = 1 ]; then fail 4 "the data of shop.db changed: customers and orders must stay as they were, so do not delete or edit rows to fit an answer; restart the task to get the data back"; else fail 4 "$NODB"; fi
exit $rc
