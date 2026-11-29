#!/bin/sh
# Task 02-utils: ~/utils.py defines is_even, factorial and count_vowels, and they return the right values.
# The student side only prints facts, root decides (D52, D191). The file is imported only as student (never
# as root), by path and with python3 -s -B (a leftover ~/utils/ folder cannot shadow it, and nothing is
# written in the home), by a small harness: one python3 process for the import and one for each function,
# each with no stdin, a 3 s limit and its stderr thrown away. The harness holds no expected value and no
# verdict: it binds what it needs (repr, type, write) to module globals before the student's file is imported, and
# then reports, for every input, only the type name and the repr of what came back (or E and the exception
# name) as short lines of safe characters on a separate file descriptor. Its stdout is cut at 64 KB (head -c)
# and only counted, and the reader is bounded too, so a background process holding the pipe cannot stall
# the check. After 9 s no new run starts (the manager stops a check at 20 s). Root, outside su, holds the
# expected values and compares them. Each python3 gets a 96 MB address-space limit (ulimit -v), so a huge
# string fails fast instead of exhausting the lab's memory, and root prints a line for every item even when
# the reader printed nothing.
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
cat > "$d/h.py" <<'PYTHON'
import importlib.util
import os
import sys

_write, _exit, _repr, _type, _getattr, _callable, _Base = os.write, os._exit, repr, type, getattr, callable, BaseException
_spec, _module, _join = importlib.util.spec_from_file_location, importlib.util.module_from_spec, "".join
_safe = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 _.,'()[]{}:+-/=<>!")
fd = os.dup(3)
os.close(3)


def say(text):
    try:
        line = _join(c if c in _safe else "?" for c in text)[:70]
    except _Base:
        line = "?"
    _write(fd, (line + "\n").encode("ascii"))


# the inputs, in the same order as the cases in check.sh
INPUTS = {
    "is_even": [0, 7, 10, -3, -8, 1001, 12345678, -1, 2],
    "factorial": [0, 1, 3, 6, 10, 11, 2, 20],
    "count_vowels": ["PYTHON", "AEIOU aeiou", "rhythm", "", "Education", "sky", "Programming is fun", "Hello World", "queue", "xyz"],
}

what = sys.argv[1]
sys.path.append("/home/student")
try:
    spec = _spec("utils", "/home/student/utils.py")
    mod = _module(spec)
    spec.loader.exec_module(mod)
except _Base as e:
    say("IMPORT " + _type(e).__name__)
    _exit(0)
if what == "import":
    say("OK")
    _exit(0)
func = _getattr(mod, what, None)
if not _callable(func):
    say("NOFUNC")
    _exit(0)
for arg in INPUTS[what]:
    try:
        got = func(arg)
        line = "R " + _type(got).__name__ + " " + _repr(got)
    except _Base as e:
        line = "E " + _type(e).__name__
    say(line)
_exit(0)
PYTHON
dead=0
t0=$(date +%s)
run() {
  k=$1
  if [ "$dead" = 1 ]; then printf 'X %s TO 0 \n' "$k"; return; fi
  if [ $(( $(date +%s) - t0 )) -ge 9 ]; then printf 'X %s T 0 \n' "$k"; return; fi
  : >"$d/r"
  rm -f "$d/rc"
  # the exit code is written by the inner sh, so a real timeout (no file) is told from sys.exit(124)
  timeout -k 1 3 sh -c 'ulimit -v 98304 2>/dev/null; python3 -s -B "$0" "$1" </dev/null 2>/dev/null 3>"$2"; echo $? >"$3"' "$d/h.py" "$k" "$d/r" "$d/rc" | timeout -k 1 4 stdbuf -o0 head -c 65536 >"$d/o"
  rc=$(head -c 4 "$d/rc" 2>/dev/null | tr -dc '0-9')
  [ -n "$rc" ] || rc=TO
  [ "$rc" = TO ] && [ "$k" = import ] && dead=1
  printf 'X %s %s %s %s\n' "$k" "$rc" "$(wc -c <"$d/o")" "$(head -c 1500 "$d/r" | tr '\n\000' '|?')"
}
if [ -f /home/student/utils.py ]; then echo "S ok"; else echo "S missing"; fi
if [ -f /home/student/utils.py ]; then
  run import
  run is_even
  run factorial
  run count_vowels
fi
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# x KEY: r = exit code (- when there is no fact, TO for a real timeout, T when it was not run), sz = bytes
# printed, o = what the harness said, lines joined with |
x() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  r=${g%% *}; g=${g#* }; sz=${g%% *}; o=${g#* }
  [ -n "$r" ] || { r=-; sz=0; o=; }
  o=${o%|}
}
# safe: student-derived words as one short printable line
safe() { printf '%s' "$1" | tr -c '[:print:]' '?' | cut -c1-90; }
# cases FUNCTION: the hidden cases, one per line as "input|type and value expected" (the order of INPUTS in the harness)
cases() {
  case $1 in
    is_even) printf '%s\n' '0|bool True' '7|bool False' '10|bool True' '-3|bool False' '-8|bool True' '1001|bool False' '12345678|bool True' '-1|bool False' '2|bool True' ;;
    factorial) printf '%s\n' '0|int 1' '1|int 1' '3|int 6' '6|int 720' '10|int 3628800' '11|int 39916800' '2|int 2' '20|int 2432902008176640000' ;;
    count_vowels) printf '%s\n' "'PYTHON'|int 1" "'AEIOU aeiou'|int 10" "'rhythm'|int 0" "''|int 0" "'Education'|int 5" "'sky'|int 0" "'Programming is fun'|int 5" "'Hello World'|int 3" "'queue'|int 4" "'xyz'|int 0" ;;
  esac
}

st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
[ -n "$st" ] || { for i in 1 2 3 4; do fail $i "the check could not run this time; run it again"; done; exit 1; }
if [ "$st" != ok ]; then
  fail 1 "the file ~/utils.py does not exist; create it with nano ~/utils.py"
  for i in 2 3 4; do fail $i "~/utils.py cannot be imported yet; fix the first item"; done
  exit 1
fi
x import
if [ "$sz" -ge 65536 ]; then
  fail 1 "importing ~/utils.py printed far too much text; keep loops and print calls out of the top level of the file"
  for i in 2 3 4; do fail $i "~/utils.py cannot be imported yet; fix the first item"; done
  exit 1
fi
if [ "$r" = TO ]; then
  fail 1 "importing ~/utils.py ran for more than 3 seconds; keep loops, input() and sleeps out of the top level of the file"
  for i in 2 3 4; do fail $i "~/utils.py cannot be imported yet; fix the first item"; done
  exit 1
fi
case $o in
  OK) pass 1 ;;
  IMPORT*)
    fail 1 "Python cannot import ~/utils.py ($(safe "${o#IMPORT }")); run cd ~ && python3 -c 'import utils' yourself and read the error"
    for i in 2 3 4; do fail $i "~/utils.py cannot be imported yet; fix the first item"; done
    exit 1 ;;
  *)
    fail 1 "importing ~/utils.py did not finish normally; keep exit calls and endless loops out of the top level of the file"
    for i in 2 3 4; do fail $i "~/utils.py cannot be imported yet; fix the first item"; done
    exit 1 ;;
esac
# item ITEM FUNCTION TIP: the harness reported one "type value" (or E name) per input; root compares them
item() {
  n=$1; f=$2; tip=$3
  x "$f"
  if [ "$sz" -ge 65536 ]; then fail "$n" "$f printed far too much text; it should return its answer and print nothing"; return; fi
  case $r in
    T) fail "$n" "the check ran out of time before it could test $f: make the other functions and the file import faster"; return ;;
    TO) fail "$n" "$f ran for more than 3 seconds; it should return an answer quickly and not loop forever or wait for input"; return ;;
  esac
  case $o in
    NOFUNC) fail "$n" "the file ~/utils.py has no function named $f; define it with def $f(...):"; return ;;
    IMPORT*) fail "$n" "$f did not give an answer; make it return its result with return, and do not exit the program"; return ;;
  esac
  set -f
  IFS='|'; set -- $o; unset IFS
  bad=
  while IFS='|' read -r a w; do
    got=${1-}; [ $# -eq 0 ] || shift
    [ "$got" = "R $w" ] && continue
    wt=${w%% *}; wv=${w#* }
    case $got in
      '') bad="$f($a) did not give an answer; make it return its result with return, and do not exit the program"; tip= ;;
      E\ *) bad="$f($a) should give $wv, it stopped with an error ($(safe "${got#E }"))" ;;
      R\ *)
        t=${got#R }; ty=${t%% *}; val=${t#* }
        if [ "$ty" != "$wt" ]; then
          bad="$f($a) should give $wv, it gave $(safe "$val"), a value of type $(safe "$ty") when the answer must be of type $wt"
        else
          bad="$f($a) should give $wv, it gave $(safe "$val")"
        fi ;;
      *) bad="$f($a) did not give a usable answer"; tip= ;;
    esac
    break
  done <<CASES
$(cases "$f")
CASES
  set +f
  if [ -n "$bad" ]; then fail "$n" "$bad${tip:+; $tip}"; else pass "$n"; fi
}
item 2 is_even "return a bool: n % 2 == 0 is True for even numbers (0 and negatives too), and print is not return"
item 3 factorial "return the product 1 * 2 * ... * n as a number (the product starts at 1, so factorial(0) is 1), and use return, not print"
item 4 count_vowels "count a, e, i, o, u in upper and lower case (y is not a vowel), count every one, and return the number"
exit $rc
