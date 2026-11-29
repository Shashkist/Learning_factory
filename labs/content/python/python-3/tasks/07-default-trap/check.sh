#!/bin/sh
# Task 07-default-trap: ~/basket.py defines add_item(item, items=None).
# The student's module is imported only as student (never as root), through python3 -I -s -B (the
# home is added to the path by hand), by a small driver that sends only facts (what add_item gave
# back as JSON, and its types) on a separate file descriptor (what the student's code prints never
# counts); root compares them with the right answers. No stdin, a 4 s limit per run and the output capped inside the pipe; the first
# run that hangs ends the runs. Nothing is written in the student's home. The student side prints
# facts, root decides (D52, D191).
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
S=/home/student/basket.py
dead=0
t0=$(date +%s)
run() {
  k=$1; shift
  if [ "$dead" = 1 ]; then printf 'X %s 124 \n' "$k"; return; fi
  if [ $(( $(date +%s) - t0 )) -ge 9 ]; then printf 'X %s T \n' "$k"; return; fi
  rm -f "$d/rc"
  { timeout -k 1 4 python3 -B "$@" </dev/null 2>/dev/null; echo $? >"$d/rc"; } | timeout -k 1 5 head -c 16384 >"$d/o"
  rc=$(cat "$d/rc" 2>/dev/null)
  case $rc in 124|137) dead=1;; esac
  printf 'X %s %s %s\n' "$k" "${rc:-1}" "$(base64 -w0 <"$d/o")"
}
if [ -f "$S" ]; then echo "S ok"; else echo "S missing"; fi
[ -f "$S" ] || exit 0
D='import os, sys, json, base64
real = os.fdopen(os.dup(1), "w")
rd, wr = os.pipe()
os.dup2(wr, 1)
os.close(wr)
sys.stdout = open(1, "w", closefd=False)
def say(*a):
    real.write(" ".join(a) + "\n")
    real.flush()
def enc(s):
    return base64.b64encode(s).decode()
sys.path.insert(0, "/home/student")
try:
    import basket
except BaseException:
    say("R noimport")
    os._exit(0)
f = getattr(basket, "add_item", None)
if not callable(f):
    say("R nofunc")
    os._exit(0)
try:
    if sys.argv[1] == "basic":
        out = [f("z"), f("c", ["x"]), f("e", items=["y"])]
    else:
        out = [f("a"), f("b"), f("c")]
    res = json.dumps(out, default=repr)[:4000]
    kinds = json.dumps([type(o).__name__ for o in out])[:400]
except BaseException:
    say("R error")
    os._exit(0)
sys.stdout.flush()
os.set_blocking(rd, False)
try:
    seen = os.read(rd, 2000)
except OSError:
    seen = b""
say("R done", enc(res.encode()), enc(kinds.encode()), enc(seen))
os._exit(0)'
run basic -I -s -c "$D" basic
run share -I -s -c "$D" share
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# verdict KEY WANT KINDS: v = ok or bad (root compared the facts to WANT and KINDS), what the driver
# said (error noimport nofunc), echo, timeout, or none
verdict() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  r=${g%% *}; b=${g#* }
  case $r in 124|137|T) v=timeout; return;; esac
  line=$(printf '%s' "$b" | base64 -d 2>/dev/null | tail -n 1 | head -c 8000)
  v=none
  case $line in
    "R noimport") v=noimport;;
    "R nofunc") v=nofunc;;
    "R error") v=error;;
    "R done "*)
      got=$(printf '%s' "$line" | cut -d' ' -f3 | base64 -d 2>/dev/null)
      kinds=$(printf '%s' "$line" | cut -d' ' -f4 | base64 -d 2>/dev/null)
      if printf '%s' "$line" | cut -d' ' -f5 | base64 -d 2>/dev/null | grep -Eq '^[[:space:]]*(PASS|FAIL)([[:space:]]|$)'; then
        v=echo
      elif [ "$got" = "$2" ] && { [ -z "$3" ] || [ "$kinds" = "$3" ]; }; then
        v=ok
      else
        v=bad
      fi;;
  esac
}
st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
if [ "$st" != ok ]; then
  fail 1 "the file ~/basket.py does not exist; create it with nano ~/basket.py"
  fail 2 "~/basket.py cannot be used yet; fix the first item"
  fail 3 "~/basket.py cannot be used yet; fix the first item"
  exit 1
fi
verdict basic '[["z"], ["x", "c"], ["y", "e"]]' '["list", "list", "list"]'
vb=$v
case $vb in
  timeout|none|noimport|nofunc|echo)
    case $vb in
      timeout) h="~/basket.py ran for more than 4 seconds when it was imported or when add_item was called; it should only define the function and stop, not wait for input or loop forever";;
      noimport) h="~/basket.py could not be imported: run python3 -c 'import basket' in your home folder and read the error";;
      echo) h="~/basket.py prints PASS or FAIL lines; the check does its own testing, so remove the prints that look like test results from the file";;
      nofunc) h="~/basket.py does not define a function named add_item: start with def add_item(item, items=None):";;
      *) h="the check got no answer from ~/basket.py: run python3 -c 'import basket' in your home folder and read the error";;
    esac
    fail 1 "$h"
    fail 2 "~/basket.py cannot be used yet; fix the first item"
    fail 3 "~/basket.py cannot be used yet; fix the first item"
    exit 1;;
esac
pass 1
if [ "$vb" = ok ]; then
  pass 2
elif [ "$vb" = error ]; then
  fail 2 "add_item raised an error: add_item(\"z\") must work without a list (start from an empty list), and add_item(\"c\", [\"x\"]) must work with one; run them yourself and read the error"
else
  fail 2 "add_item must return a list: add_item(\"z\") gives [\"z\"], add_item(\"c\", [\"x\"]) gives [\"x\", \"c\"] (the items that were given, then the new item) and add_item(\"e\", items=[\"y\"]) gives [\"y\", \"e\"]"
fi
verdict share '[["a"], ["b"], ["c"]]' ''
if [ "$v" = ok ]; then
  pass 3
else
  fail 3 "two calls must not share one list: add_item(\"a\") and then add_item(\"b\") must give [\"b\"], not [\"a\", \"b\"]; look at the default value of items: a default value is created once, when the def line runs, and is shared between calls, so use a default that cannot be changed and make a new list inside the function"
fi
exit $rc
