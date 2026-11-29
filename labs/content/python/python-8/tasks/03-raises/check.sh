#!/bin/sh
# Task 03-raises: tests with pytest.raises that notice when parse_age stops raising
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
mkdir "$w/real" || exit 1
cat >"$w/real/ages.py" <<'MOD_EOF'
def parse_age(text):
    digits = text[1:] if text.startswith("-") else text
    if not (digits.isascii() and digits.isdigit()):
        raise ValueError("not a number")
    n = int(text)
    if n < 0 or n > 150:
        raise ValueError("out of range")
    return n
MOD_EOF
mkdir "$w/eqv" || exit 1
cat >"$w/eqv/ages.py" <<'MOD_EOF'
def parse_age(text):
    negative = text.startswith("-")
    digits = text[1:] if negative else text
    if not digits.isdigit() or not digits.isascii():
        raise ValueError("not a number")
    n = int(text)
    if not 0 <= n <= 150:
        raise ValueError("out of range")
    return n
MOD_EOF
mkdir "$w/nan" || exit 1
cat >"$w/nan/ages.py" <<'MOD_EOF'
def parse_age(text):
    digits = text[1:] if text.startswith("-") else text
    if not (digits.isascii() and digits.isdigit()):
        return 0
    n = int(text)
    if n < 0 or n > 150:
        raise ValueError("out of range")
    return n
MOD_EOF
mkdir "$w/neg" || exit 1
cat >"$w/neg/ages.py" <<'MOD_EOF'
def parse_age(text):
    digits = text[1:] if text.startswith("-") else text
    if not (digits.isascii() and digits.isdigit()):
        raise ValueError("not a number")
    n = int(text)
    if n > 150:
        raise ValueError("out of range")
    return n
MOD_EOF
chmod -R a+rX "$w"
facts=$(W="$w" su student -s /bin/sh -c '/bin/sh -s' 2>/dev/null <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
mkdir "$d/src"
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
T=/home/student/raises/test_ages.py
if [ -f "$T" ] && [ ! -h "$T" ]; then
  head -c 65536 "$T" >"$d/src/test_ages.py" 2>/dev/null
  echo "S ok"
else
  echo "S missing"
fi
if [ -f "$d/src/test_ages.py" ] && grep -v '^[[:space:]]*#' "$d/src/test_ages.py" | grep -q 'pytest\.raises'; then
  echo "G 1"
else
  echo "G 0"
fi
for k in $(for k in real eqv nan neg; do printf '%s %s\n' "$(rnd)" "$k"; done | sort | cut -d" " -f2); do
  runpt "$k" "$W/$k"
done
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
st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
if [ "$st" = ok ]; then
  pass 1
else
  fail 1 "the file ~/raises/test_ages.py does not exist; create it with nano ~/raises/test_ages.py"
  fail 2 "there are no tests yet; fix the first item"
  fail 3 "there are no tests yet; fix the first item"
  fail 4 "there are no tests yet; fix the first item"
  fail 5 "there are no tests yet; fix the first item"
  exit 1
fi
gu=$(printf '%s\n' "$facts" | sed -n 's/^G //p' | head -n 1)
if [ "$gu" = 1 ]; then
  pass 2
else
  fail 2 "the tests do not use pytest.raises; write with pytest.raises(ValueError): and call parse_age inside the block"
fi
x eqv
if good; then eqok=1; else eqok=0; fi
x real
if [ "$have" = 0 ]; then
  m=$(noresult "your tests")
  fail 3 "$m"; fail 4 "$m"; fail 5 "$m"
  exit 1
fi
if ! good; then
  fail 3 "$(whybad test_ages.py '~/raises')"
  fail 4 "first make your tests pass on the real parse_age"
  fail 5 "first make your tests pass on the real parse_age"
  exit 1
elif [ "$eqok" != 1 ]; then
  fail 3 "your tests fail on a rewritten parse_age that behaves the same as the real one: a test must check only what parse_age() does, not a leftover file, the order of runs, the time or the source"
  fail 4 "first make your tests pass on every correct parse_age"
  fail 5 "first make your tests pass on every correct parse_age"
  exit 1
fi
pass 3
x nan
if killed; then
  pass 4
elif [ "$have" = 0 ]; then
  fail 4 "$(noresult "your tests on a changed parse_age")"
else
  fail 4 "your tests still pass when parse_age stops raising for text that is not a number: add a test that gives it text such as abc and expects ValueError"
fi
x neg
if killed; then
  pass 5
elif [ "$have" = 0 ]; then
  fail 5 "$(noresult "your tests on a changed parse_age")"
else
  fail 5 "your tests still pass when parse_age stops raising for a negative number: add a test that gives it -1 and expects ValueError"
fi
exit $rc
