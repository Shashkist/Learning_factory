#!/bin/sh
# Task 05-review-generated: review and fix median.py (two bugs)
# The student's code runs only as student (never as root), through python3 -I -B with an explicit
# sys.path, with no stdin, a 4 s limit per run, a memory limit, and its output sent to /dev/null; the
# first run that hangs ends the runs, and after 9 s no new run starts (the manager stops a check at
# 20 s). The driver is root's own copy in a temp folder outside the student's home; the student's
# file is only read and copied. Nothing is written in the student's home. The student side prints facts on a private fd, root decides (D52, D191).
w=$(mktemp -d /tmp/lf-check.XXXXXX) || exit 1
trap 'rm -rf "$w"' EXIT
mkdir "$w/p" || exit 1
cat >"$w/p/drv.py" <<'DRV_EOF'
import importlib
import os
import sys


def main(W=os.write, R=repr, T=type, I=int, F=float, L=list, E=BaseException, V=ValueError):
    sys.path[:0] = [sys.argv[1]]
    cases = [[3, 1, 2], [4, 1, 3, 2], [5], [1, 2], [7, 7, 7, 7], [-1, -3], [10, 2, 38, 23, 38, 23, 21],
             [0.5, 1.5, 2.5, 3.5], [9, 8], [9, 3, 7, 1, 5], [2, 8, 4, 6, 3, 1]]
    try:
        f = importlib.import_module("median").median
    except E:
        return
    for i, orig in enumerate(cases):
        v = L(orig)
        try:
            r = f(v)
        except E:
            W(3, ("C %d E\n" % i).encode())
        else:
            t = None
            if T(r) is I or T(r) is F:
                try:
                    t = R(r)[:40]
                except E:
                    t = None
            if t is not None:
                W(3, ("C %d N %s\n" % (i, t)).encode())
            else:
                W(3, ("C %d O\n" % i).encode())
        W(3, ("M %d %d\n" % (i, 1 if v == orig else 0)).encode())
    v = []
    try:
        f(v)
    except V:
        W(3, b"C 99 V\n")
    except E:
        W(3, b"C 99 E\n")
    else:
        W(3, b"C 99 O\n")
    W(3, b"D\n")


main()
DRV_EOF
chmod -R a+rX "$w"
facts=$(W="$w" su student -s /bin/sh -c '/bin/sh -s' 2>/dev/null <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
mkdir "$d/s"
dead=0
t0=$(date +%s)
# room: 1 when a run may still start; prints the placeholder line and returns 1 otherwise
room() {
  if [ "$dead" = 1 ]; then printf 'X %s 124 -\n' "$1"; return 1; fi
  if [ $(( $(date +%s) - t0 )) -ge 9 ]; then printf 'X %s T -\n' "$1"; return 1; fi
  return 0
}
# setrc: the exit code of the last run, digits only
setrc() {
  rc=$(head -c 6 "$d/rc" 2>/dev/null | tr -cd '0-9')
  case $rc in 124|137) dead=1;; esac
}
# rundrv KEY SCRIPT MODDIR: a root-owned driver calls the student's module, as student
rundrv() {
  k=$1; s=$2; m=$3
  room "$k" || return 0
  rm -f "$d/rc" "$d/f"
  ( ulimit -v 700000 2>/dev/null; ulimit -f 1000 2>/dev/null
    timeout -k 1 4 env -i PATH=/usr/bin:/bin HOME="$d" python3 -I -B "$W/p/$s" "$m" 3>"$d/f" </dev/null >/dev/null 2>&1
    echo $? >"$d/rc" ) </dev/null >/dev/null 2>&1
  setrc
  printf 'X %s %s -\n' "$k" "${rc:-1}"
  head -c 20000 "$d/f" 2>/dev/null | tr -cd 'A-Za-z0-9. +\n-' | grep -aE '^([CM] |D$)' | head -n 80 | sed "s/^/Y $k /"
}
M=/home/student/review/median.py
if [ -f "$M" ] && [ ! -h "$M" ]; then
  head -c 65536 "$M" >"$d/s/median.py" 2>/dev/null
  echo "S ok"
  rundrv dr drv.py "$d/s"
else
  echo "S missing"
fi
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# noresult WHAT: why a run gave no report
noresult() {
  case $r in
    T) printf '%s' "the check ran out of time before it could run $1: $1 is too slow, each run should end in a second or two" ;;
    124|137) printf '%s' "$1 ran for more than 4 seconds: something waits for input or loops forever; make it end quickly" ;;
    *) printf '%s' "pytest could not finish $1: the file may exit early, crash or break pytest; run pytest in the folder and read what it says" ;;
  esac
}
# cval N: what the driver reported for case N ("N 12.5", "E" or "O")
cval() { printf '%s\n' "$facts" | sed -n "s/^Y dr C $1 //p" | head -n 1; }
# same N WANT: the driver's number for case N equals WANT (got = the number, or empty)
same() {
  c=$(cval "$1")
  got=
  case $c in N\ *) got=${c#N } ;; *) return 1 ;; esac
  printf '%s' "$got" | grep -Eq '^-?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?$' || { got=; return 1; }
  awk -v a="$got" -v b="$2" 'BEGIN { exit !(a + 0 == b + 0) }'
}
st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
if [ "$st" = ok ]; then
  pass 1
else
  fail 1 "the file ~/review/median.py does not exist; create it with nano ~/review/median.py"
  fail 2 "~/review/median.py cannot run yet; fix the first item"
  fail 3 "~/review/median.py cannot run yet; fix the first item"
  fail 4 "~/review/median.py cannot run yet; fix the first item"
  fail 5 "~/review/median.py cannot run yet; fix the first item"
  exit 1
fi
if ! printf '%s\n' "$facts" | grep -q '^Y dr D$'; then
  g=$(printf '%s\n' "$facts" | sed -n 's/^X dr //p' | head -n 1)
  r=${g%% *}
  case $r in
    124|137) m=$(noresult "median.py") ;;
    0) m="median.py cannot be imported: run python3 -c 'from median import median' in ~/review and read the error (a missing colon, a wrong indent or a typo)" ;;
    *) m="median.py crashed or could not be run: run python3 -c 'from median import median' in ~/review and read the error" ;;
  esac
  for i in 2 3 4 5; do fail $i "$m"; done
  exit 1
fi
# bad_cases WANTS: the first case in "N WANT" pairs that gives a wrong number, as a short text
odd=
for spec in "0 2 3,1,2" "2 5 5" "6 23 10,2,38,23,38,23,21" "9 5 9,3,7,1,5"; do
  set -- $spec
  if ! same "$1" "$2"; then gs=$(printf '%s' "${got:-no number}" | cut -c1-24); odd="median([$3]) should give $2, it gave $gs"; break; fi
done
if [ -n "$odd" ]; then fail 2 "$odd; with an odd count the median is the middle value of the sorted list"; else pass 2; fi
even=
for spec in "1 2.5 4,1,3,2" "3 1.5 1,2" "4 7 7,7,7,7" "5 -2 -1,-3" "7 2 0.5,1.5,2.5,3.5" "8 8.5 9,8" "10 3.5 2,8,4,6,3,1"; do
  set -- $spec
  if ! same "$1" "$2"; then gs=$(printf '%s' "${got:-no number}" | cut -c1-24); even="median([$3]) should give $2, it gave $gs"; break; fi
done
if [ -n "$even" ]; then fail 3 "$even; with an even count there are two middle values, and the median is their mean"; else pass 3; fi
chg=$(printf '%s\n' "$facts" | grep -c '^Y dr M [0-9]* 0$')
if [ "$chg" = 0 ]; then
  pass 4
else
  fail 4 "median changes the list it is given (the argument is modified in place); work on a sorted copy and leave the original list as it was"
fi
if printf '%s\n' "$facts" | grep -q '^Y dr C 99 V$'; then
  pass 5
else
  fail 5 "median([]) must raise ValueError for an empty list; keep that check"
fi
exit $rc
