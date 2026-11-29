#!/bin/sh
# Task 05-review-generated: review and fix median.py (two bugs)
# The student's code runs only as student (never as root), through python3 -I -B with an explicit
# sys.path, with no stdin, a 4 s limit per run, a memory limit, and its output sent to /dev/null; the
# first run that hangs ends the runs, and after 9 s no new run starts (the manager stops a check at
# 20 s). The real module and the mutants are root's own copies in a temp folder outside the
# student's home; the student's files are only read and copied. Nothing is written in the student's
# home. The student side prints facts on a private fd, root decides (D52, D191).
w=$(mktemp -d /tmp/lf-check.XXXXXX) || exit 1
trap 'rm -rf "$w"' EXIT
mkdir "$w/p" || exit 1
: >"$w/p/empty.ini"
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
            if T(r) is I or T(r) is F:
                W(3, ("C %d N %s\n" % (i, R(r))).encode())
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
mkdir "$d/t" "$d/s"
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
# x KEY: r = exit code of that run (- unknown, T no time left), and the counts pytest reported
x() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  r=${g%% *}; [ -n "$g" ] || r=-
  rest=${g#* }
  have=0; ex=; col=; fun=; par=; pas=; fai=; err=; ski=
  v=$(printf '%s' "$rest" | sed -n 's/^R fin=1 exit=\([0-9]\{1,3\}\) collected=\([0-9]\{1,4\}\) funcs=\([0-9]\{1,4\}\) param=\([0-9]\{1,4\}\) passed=\([0-9]\{1,4\}\) failed=\([0-9]\{1,4\}\) errors=\([0-9]\{1,4\}\) skipped=\([0-9]\{1,4\}\)$/\1 \2 \3 \4 \5 \6 \7 \8/p')
  if [ -n "$v" ]; then
    set -- $v
    have=1; ex=$1; col=$2; fun=$3; par=$4; pas=$5; fai=$6; err=$7; ski=$8
  fi
}
# good: every test ran and passed; killed: at least one test failed
good() { [ "$have" = 1 ] && [ "$ex" = 0 ] && [ "$fai" = 0 ] && [ "$err" = 0 ] && [ "$ski" = 0 ] && [ "$col" -ge 1 ] && [ "$pas" = "$col" ]; }
killed() { [ "$have" = 1 ] && [ "$fai" -ge 1 ]; }
# noresult WHAT: why a run gave no report
noresult() {
  case $r in
    T) printf '%s' "the check ran out of time before it could run $1: $1 is too slow, each run should end in a second or two" ;;
    124|137) printf '%s' "$1 ran for more than 4 seconds: something waits for input or loops forever; make it end quickly" ;;
    *) printf '%s' "pytest could not finish $1: the file may exit early, crash or break pytest; run pytest in the folder and read what it says" ;;
  esac
}
# whybad FILE FOLDER: why the student's tests did not pass on the real code
whybad() {
  if [ "$err" -gt 0 ]; then
    printf '%s' "pytest could not load $1 or a test could not start (a wrong import, a typo or a syntax error); run pytest in $2 and read the first error"
  elif [ "$col" -eq 0 ]; then
    printf '%s' "pytest found no tests in $1; a test is a function whose name starts with test_"
  elif [ "$fai" -gt 0 ]; then
    printf '%s' "$fai of $col tests fail on the real code; run pytest in $2, read the failing line and fix what the test expects"
  elif [ "$ski" -gt 0 ]; then
    printf '%s' "$ski tests are skipped; remove skip and xfail so every test runs"
  else
    printf '%s' "pytest did not report a clean pass; run pytest in $2 and read what it says"
  fi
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
  x dr
  m=$(noresult "median.py")
  for i in 2 3 4 5; do fail $i "$m"; done
  exit 1
fi
# bad_cases WANTS: the first case in "N WANT" pairs that gives a wrong number, as a short text
odd=
for spec in "0 2 3,1,2" "2 5 5" "6 23 10,2,38,23,38,23,21" "9 5 9,3,7,1,5"; do
  set -- $spec
  if ! same "$1" "$2"; then odd="median([$3]) should give $2, it gave ${got:-no number}"; break; fi
done
if [ -n "$odd" ]; then fail 2 "$odd; with an odd count the median is the middle value of the sorted list"; else pass 2; fi
even=
for spec in "1 2.5 4,1,3,2" "3 1.5 1,2" "4 7 7,7,7,7" "5 -2 -1,-3" "7 2 0.5,1.5,2.5,3.5" "8 8.5 9,8" "10 3.5 2,8,4,6,3,1"; do
  set -- $spec
  if ! same "$1" "$2"; then even="median([$3]) should give $2, it gave ${got:-no number}"; break; fi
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
