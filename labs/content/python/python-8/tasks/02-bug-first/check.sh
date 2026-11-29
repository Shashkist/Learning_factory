#!/bin/sh
# Task 02-bug-first: a failing test for the clamp bug first, then the fix
# The student's code runs only as student (never as root), through python3 -I -B with an explicit
# sys.path, with no stdin, a 4 s limit per run, a memory limit, and its output sent to /dev/null; the
# first run that hangs ends the runs, and after 9 s no new run starts (the manager stops a check at
# 20 s). The real module and the mutants are root's own copies in a temp folder outside the
# student's home; the student's files are only read and copied. Nothing is written in the student's
# home. The student side prints facts on a private fd, root decides (D52, D191).
# Every run gets a fresh copy of the student's tests and of the module in randomly named
# folders, the runs come in a random order, and rewritten modules that behave the same as the
# real one must stay green, so tests that remember an earlier run or read the source fail.
w=$(mktemp -d /tmp/lf-check.XXXXXX) || exit 1
trap 'rm -rf "$w"' EXIT
mkdir "$w/p" || exit 1
: >"$w/p/empty.ini"
cat >"$w/p/lfplug.py" <<'PLUG_EOF'
import os

_write = os.write
_s = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0, "collected": 0, "funcs": 0, "param": 0}


def pytest_collection_modifyitems(session, config, items):
    _s["collected"] = len(items)
    _s["funcs"] = len({i.nodeid.split("[")[0] for i in items})
    _s["param"] = sum(1 for i in items if hasattr(i, "callspec"))


def pytest_collectreport(report):
    if report.failed:
        _s["errors"] += 1


def pytest_runtest_logreport(report):
    if report.when == "call":
        if report.passed:
            _s["passed"] += 1
        elif report.failed:
            _s["failed"] += 1
        else:
            _s["skipped"] += 1
    elif report.failed:
        _s["errors"] += 1
    elif report.skipped:
        _s["skipped"] += 1


def pytest_sessionfinish(session, exitstatus):
    line = (
        "R fin=1 exit=%d collected=%d funcs=%d param=%d passed=%d failed=%d errors=%d skipped=%d\n"
        % (int(exitstatus), _s["collected"], _s["funcs"], _s["param"], _s["passed"], _s["failed"],
           _s["errors"], _s["skipped"])
    )
    try:
        _write(3, line.encode())
    except OSError:
        pass
PLUG_EOF
cat >"$w/p/boot.py" <<'BOOT_EOF'
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
mod, tdir = sys.argv[1], sys.argv[2]
sys.path[:0] = [here, mod]
import pytest

sys.exit(
    pytest.main(
        ["-p", "lfplug", "-p", "no:cacheprovider", "-s", "-q", "-c", here + "/empty.ini",
         "--rootdir", tdir, "--confcutdir", tdir, tdir]
    )
)
BOOT_EOF
cat >"$w/p/drv.py" <<'DRV_EOF'
import importlib
import os
import sys


def main(W=os.write, R=repr, T=type, I=int, F=float, E=BaseException):
    sys.path[:0] = [sys.argv[1]]
    cases = [(15, 0, 10), (-3, 0, 10), (5, 0, 10), (10, 0, 10), (0, 0, 10), (7, 7, 7), (100, -5, -1),
             (-100, -5, -1), (2.5, 0, 1), (11, 0, 10), (-1, -10, 10), (1000, 5, 6)]
    try:
        f = importlib.import_module("clamp").clamp
    except E:
        return
    for i, (v, lo, hi) in enumerate(cases):
        try:
            r = f(v, lo, hi)
        except E:
            W(3, ("C %d E\n" % i).encode())
            continue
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
    W(3, b"D\n")


main()
DRV_EOF
mkdir "$w/real" || exit 1
cat >"$w/real/clamp.py" <<'MOD_EOF'
def clamp(value, low, high):
    if value < low:
        return low
    return value
MOD_EOF
mkdir "$w/ref1" || exit 1
cat >"$w/ref1/clamp.py" <<'MOD_EOF'
def clamp(value, low, high):
    if value < low:
        return low
    if value > high:
        return high
    return value
MOD_EOF
mkdir "$w/ref2" || exit 1
cat >"$w/ref2/clamp.py" <<'MOD_EOF'
def clamp(value, low, high):
    result = value
    if value < low:
        result = low
    elif value > high:
        result = high
    return result
MOD_EOF
chmod -R a+rX "$w"
facts=$(W="$w" su student -s /bin/sh -c '/bin/sh -s' 2>/dev/null <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
mkdir "$d/src" "$d/s"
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
# rnd: 12 random hex digits
rnd() { head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n'; }
# runpt KEY MODDIR: fresh copies of the student's tests and of the module in MODDIR, in randomly
# named folders, run as student
runpt() {
  k=$1; m=$2
  room "$k" || return 0
  td="$d/t$(rnd)"; md="$d/m$(rnd)"
  mkdir "$td" "$md"
  cp "$d/src"/* "$td/" 2>/dev/null
  cp "$m"/* "$md/" 2>/dev/null
  rm -f "$d/rc" "$d/f"
  ( ulimit -v 700000 2>/dev/null; ulimit -f 1000 2>/dev/null
    timeout -k 1 4 env -i PATH=/usr/bin:/bin HOME="$d" PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -I -B "$W/p/boot.py" "$md" "$td" 3>"$d/f" </dev/null >/dev/null 2>&1
    echo $? >"$d/rc" ) </dev/null >/dev/null 2>&1
  rm -rf "$td" "$md"
  setrc
  r=$(head -c 20000 "$d/f" 2>/dev/null | grep -a '^R ' | tail -n 1 | tr -cd 'A-Za-z0-9= ' | head -c 200)
  printf 'X %s %s %s\n' "$k" "${rc:-1}" "${r:--}"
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
T=/home/student/bug/test_clamp.py
if [ -f "$T" ] && [ ! -h "$T" ]; then
  head -c 65536 "$T" >"$d/src/test_clamp.py" 2>/dev/null
  echo "S ok"
else
  echo "S missing"
fi
keys="bug ref1 ref2"
C=/home/student/bug/clamp.py
if [ -f "$C" ] && [ ! -h "$C" ]; then
  head -c 65536 "$C" >"$d/s/clamp.py" 2>/dev/null
  echo "C ok"
  keys="$keys fix"
else
  echo "C missing"
fi
for k in $(for k in $keys; do printf '%s %s\n' "$(rnd)" "$k"; done | sort | cut -d" " -f2); do
  case $k in
    bug) runpt bug "$W/real" ;;
    fix) runpt fix "$d/s" ;;
    *) runpt "$k" "$W/$k" ;;
  esac
done
[ -f "$d/s/clamp.py" ] && rundrv dr drv.py "$d/s"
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
  fail 1 "the file ~/bug/test_clamp.py does not exist; create it with nano ~/bug/test_clamp.py"
  fail 2 "there are no tests yet; fix the first item"
  fail 3 "there are no tests yet; fix the first item"
  fail 4 "there are no tests yet; fix the first item"
  exit 1
fi
cst=$(printf '%s\n' "$facts" | sed -n 's/^C //p' | head -n 1)
eqok=1
for k in ref1 ref2; do
  x $k
  good || eqok=0
done
EQMSG="your tests fail on a correct clamp: they must fail on the buggy clamp and pass on every correct one, so check only what clamp() returns, not a leftover file, the order of runs, the time or the source"
x bug
if [ "$have" = 0 ]; then
  fail 2 "$(noresult "your tests")"
elif killed && [ "$eqok" != 1 ]; then
  fail 2 "$EQMSG"
elif killed; then
  pass 2
elif good; then
  fail 2 "your tests pass on the buggy clamp, so they do not catch the bug; write a test that fails first: clamp(15, 0, 10) should give 10"
else
  fail 2 "pytest could not run your tests on the buggy clamp (a wrong import or a syntax error?); run pytest in ~/bug and read the error"
fi
if [ "$cst" != ok ]; then
  fail 3 "the file ~/bug/clamp.py is missing or not a regular file; the given clamp.py must stay in ~/bug"
  fail 4 "the file ~/bug/clamp.py is missing or not a regular file; the given clamp.py must stay in ~/bug"
  exit 1
fi
x fix
if [ "$have" = 0 ]; then
  fail 3 "$(noresult "your tests on your clamp.py")"
elif good && [ "$eqok" != 1 ]; then
  fail 3 "$EQMSG"
elif good; then
  pass 3
else
  fail 3 "$(whybad test_clamp.py '~/bug'); fix ~/bug/clamp.py so that every test passes"
fi
if ! printf '%s\n' "$facts" | grep -q '^Y dr D$'; then
  x dr
  fail 4 "$(noresult "your clamp.py")"
else
  bad=
  for spec in "0 15 0 10 10" "1 -3 0 10 0" "2 5 0 10 5" "3 10 0 10 10" "4 0 0 10 0" "5 7 7 7 7" "6 100 -5 -1 -1" "7 -100 -5 -1 -5" "8 2.5 0 1 1" "9 11 0 10 10" "10 -1 -10 10 -1" "11 1000 5 6 6"; do
    set -- $spec
    if ! same "$1" "$5"; then
      gs=$(printf '%s' "${got:-no number}" | cut -c1-24)
      bad="clamp($2, $3, $4) should give $5, it gave $gs; clamp returns low below the range, high above it and the value inside"
      break
    fi
  done
  if [ -n "$bad" ]; then fail 4 "$bad"; else pass 4; fi
fi
exit $rc
