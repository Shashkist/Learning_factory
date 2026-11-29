#!/bin/sh
# Task 02-utils: ~/utils.py defines is_even, factorial and count_vowels, and they return the right values.
# The module is imported only as student (never as root), by a small harness, one python3 process for the
# import and one for each function, each with no stdin, a 3 s limit, its stderr thrown away and its stdout cut at 64 KB (head -c) and only counted
# (so nothing the student prints can be mistaken for a result, and nothing can flood). The harness
# writes its verdict to a separate file descriptor, and only its first 300 bytes are read. After 9 s no new
# run starts (the manager stops a check at 20 s). Nothing is written in the student's home (python3 -B).
# The student side prints facts, root decides (D52, D191).
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
cat > "$d/h.py" <<'PYTHON'
import os
import sys

_write, _exit = os.write, os._exit
fd = os.dup(3)
os.close(3)


def say(text):
    _write(fd, (text + "\n").encode("ascii", "replace")[:300])


def show(v):
    if v is None or type(v) in (bool, int, float):
        return repr(v)[:20]
    if type(v) is str:
        return repr(v[:20])
    return "a " + type(v).__name__[:20]


IS_EVEN = [(0, True), (7, False), (10, True), (-3, False), (-8, True), (1001, False), (12345678, True), (-1, False), (2, True)]
FACTORIAL = [(0, 1), (1, 1), (3, 6), (6, 720), (10, 3628800), (11, 39916800), (2, 2), (20, 2432902008176640000)]
VOWELS = [
    ("PYTHON", 1), ("AEIOU aeiou", 10), ("rhythm", 0), ("", 0), ("Education", 5), ("sky", 0),
    ("Programming is fun", 5), ("Hello World", 3), ("queue", 4), ("xyz", 0),
]
CASES = {"is_even": IS_EVEN, "factorial": FACTORIAL, "count_vowels": VOWELS}


def same(name, got, want):
    if name == "is_even":
        return got is want
    return type(got) is int and got == want


what = sys.argv[1]
sys.path.insert(0, "/home/student")
try:
    import utils
except BaseException as e:
    say("IMPORT " + type(e).__name__[:30])
    _exit(0)
if what == "import":
    say("OK")
    _exit(0)
func = getattr(utils, what, None)
if not callable(func):
    say("NOFUNC")
    _exit(0)
for arg, want in CASES[what]:
    try:
        got = func(arg)
        ok = same(what, got, want)
        shown = show(got)
    except BaseException as e:
        ok = False
        shown = "an error (" + type(e).__name__[:30] + ")"
    if not ok:
        say("BAD %s(%r) should give %r, it gave %s" % (what, arg, want, shown))
        _exit(0)
say("OK")
_exit(0)
PYTHON
dead=0
t0=$(date +%s)
run() {
  k=$1
  if [ "$dead" = 1 ]; then printf 'X %s 124 0 \n' "$k"; return; fi
  if [ $(( $(date +%s) - t0 )) -ge 9 ]; then printf 'X %s T 0 \n' "$k"; return; fi
  : >"$d/r"
  { timeout -k 1 3 python3 -B "$d/h.py" "$k" </dev/null 2>/dev/null 3>"$d/r"; echo $? >"$d/rc"; } | head -c 65536 >"$d/o"
  rc=$(cat "$d/rc" 2>/dev/null)
  case $rc in 124|137) [ "$k" = import ] && dead=1;; esac
  printf 'X %s %s %s %s\n' "$k" "$rc" "$(wc -c <"$d/o")" "$(head -c 300 "$d/r" | tr '\n\000' '|?')"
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
# x KEY: r = exit code (or - when there is no fact, T when it was not run), o = what the harness said
x() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  r=${g%% *}; g=${g#* }; sz=${g%% *}; o=${g#* }
  [ -n "$r" ] || { r=-; sz=0; o=; }
  o=${o%|}
}
# safe: student-derived words as one short printable line
safe() { printf '%s' "$1" | tr -c '[:print:]' '?' | cut -c1-90; }

st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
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
case $r in
  124|137) fail 1 "importing ~/utils.py ran for more than 3 seconds; keep loops, input() and sleeps out of the top level of the file"
    for i in 2 3 4; do fail $i "~/utils.py cannot be imported yet; fix the first item"; done
    exit 1 ;;
esac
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
# item ITEM FUNCTION TIP
item() {
  x "$2"
  if [ "$sz" -ge 65536 ]; then fail "$1" "$2 printed far too much text; it should return its answer and print nothing"; return; fi
  case $r in
    T) fail "$1" "the check ran out of time before it could test $2: make the other functions and the file import faster"; return ;;
    124|137) fail "$1" "$2 ran for more than 3 seconds; it should return an answer quickly and not loop forever or wait for input"; return ;;
  esac
  case $o in
    OK) pass "$1" ;;
    NOFUNC) fail "$1" "the file ~/utils.py has no function named $2; define it with def $2(...):" ;;
    BAD*) fail "$1" "$(safe "${o#BAD }"); $3" ;;
    *) fail "$1" "$2 did not give an answer; make it return its result with return, and do not exit the program" ;;
  esac
}
item 2 is_even "return a bool: n % 2 == 0 is True for even numbers (0 and negatives too), and print is not return"
item 3 factorial "return the product 1 * 2 * ... * n as a number (the product starts at 1, so factorial(0) is 1), and use return, not print"
item 4 count_vowels "count a, e, i, o, u in upper and lower case (y is not a vowel), count every one, and return the number"
exit $rc
