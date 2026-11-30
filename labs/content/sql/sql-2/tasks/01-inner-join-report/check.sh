#!/bin/sh
# Task 01-inner-join-report: the INNER JOIN report into ~/report.txt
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
f=/home/student/report.txt
fok=0
if [ -f "$f" ] && [ ! -h "$f" ]; then fok=1; timeout 5 head -c 100000 "$f" >"$w/in.txt" 2>/dev/null || : >"$w/in.txt"; fi

if [ "$fok" = 1 ]; then pass 1; else fail 1 "the file ~/report.txt does not exist (or is not a normal file); write the result of your query into it, for example with > ~/report.txt"; fi
if [ "$fok" != 1 ]; then
  fail 2 "there is no ~/report.txt yet; fix the first item"
  fail 3 "there is no ~/report.txt yet; fix the first item"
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

EXP = Counter([('customer-01', 120.0), ('customer-01', 45.5), ('customer-02', 80.0), ('customer-04', 19.9), ('customer-04', 230.0), ('customer-05', 60.25), ('customer-07', 15.0), ('customer-07', 99.5), ('customer-02', 310.0), ('customer-05', 42.0)])
lines = lines_of(text)
if lines and not any(is_num(t) or NAME.fullmatch(t) for t in lines[0]):
    lines = lines[1:]
rows = Counter()
bad = 0
nonum = 0
nonum_names = []
for toks in lines:
    names = [t for t in toks if NAME.fullmatch(t)]
    nums = [t for t in toks if is_num(t)]
    if len(toks) == 2 and len(names) == 1 and len(nums) == 1:
        try:
            rows[(names[0], round(float(nums[0]), 2))] += 1
        except (ValueError, OverflowError):
            bad += 1
    else:
        bad += 1
        if names and not nums:
            nonum += 1
            nonum_names.append(names[0])
lj = 1 if nonum and not bad - nonum and sorted(nonum_names) == ["customer-03", "customer-06", "customer-08"] else 0
print(len(lines), bad, nonum, 1 if rows == EXP and not bad else 0, lj)
PY_EOF
  res=$(timeout 10 python3 -I "$w/p.py" <"$w/in.txt" 2>/dev/null | head -c 100 | tr -cd '0-9 ')
  set -- $res
  n=${1:-x}; bad=${2:-x}; nonum=${3:-x}; match=${4:-0}; lj=${5:-0}
  if [ "$n" = 10 ] && [ "$bad" = 0 ]; then
    pass 2
  elif [ "$n" = x ]; then
    fail 2 "~/report.txt could not be read as lines of text; write the plain output of your query into it"
  elif [ "$lj" = 1 ]; then
    fail 2 "a line has a customer name but no total: a LEFT JOIN also lists the customers without orders, with an empty total; use INNER JOIN to get one line for each order"
  elif [ "$bad" != 0 ]; then
    fail 2 "$bad line(s) of ~/report.txt are not a customer name with a total; each line needs exactly two fields, the name and the total of one order, plus at most one header line"
  else
    fail 2 "~/report.txt has $n lines, 10 are expected: one line for each of the 10 orders; check the ON condition of your join and do not group the rows"
  fi
  if [ "$n" != 10 ] || [ "$bad" != 0 ]; then
    fail 3 "fix the lines first (one line for each order), then the check compares the names and the totals"
  elif [ "$match" = 1 ]; then
    pass 3
  else
    fail 3 "the customer names or the totals do not match the orders: join o.customer_id to c.id, and write the total of each order (not a sum per customer, not the city)"
  fi
fi
if same "SELECT 'c', id, name, city FROM customers ORDER BY id; SELECT 'o', id, customer_id, total FROM orders ORDER BY id;"; then pass 4; elif [ "$have" = 1 ]; then fail 4 "the data of shop.db changed: customers and orders must stay as they were, so do not delete or edit rows to fit an answer; restart the task to get the data back"; else fail 4 "$NODB"; fi
exit $rc
