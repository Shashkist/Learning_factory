#!/bin/sh
# Task 02-dedupe: ~/dedupe.py W... prints the arguments without duplicates, in the original order.
# The student's script runs only as student (never as root), through python3 -B, on argument lists
# that are not all in the task text, with no stdin, a 4 s limit per run and the output capped inside
# the pipe; the first run that hangs ends the runs, and after 9 s no new run starts (the manager
# stops a check at 20 s). Nothing is written in the student's home. The student side prints facts
# (output as base64), root decides (D52, D191).
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
S=/home/student/dedupe.py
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
run d1 "$S" pear apple pear fig apple
run d2 "$S" b a b a c
run d3 "$S" x
run d4 "$S" q r s
run d5 "$S" zed zed zed
run d6 "$S" 9 3 9 1 3 7
run d7 "$S" kiwi date kiwi banana cherry date apple
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# x KEY: r = exit code of that run (- unknown, T no time left), got = what it printed (trailing blanks trimmed)
x() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  r=${g%% *}; [ -n "$g" ] || r=-
  b=${g#* }
  got=$(printf '%s' "$b" | base64 -d 2>/dev/null | sed 's/[[:space:]]*$//')
}
# shown: what the script printed, as one short safe line
shown() {
  w=$(printf '%s' "$got" | head -c 200 | tr '\n' '/' | tr -c '[:print:]' '?' | cut -c1-40)
  [ -n "$w" ] || w=nothing
  printf '%s' "$w"
}
slow() { printf '%s' "the check ran out of time before it could try $1: the script is too slow, each run should take well under a second"; }
st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
if [ "$st" = ok ]; then
  pass 1
else
  fail 1 "the file ~/dedupe.py does not exist; create it with nano ~/dedupe.py"
  fail 2 "~/dedupe.py cannot run yet; fix the first item"
  fail 3 "~/dedupe.py cannot run yet; fix the first item"
  fail 4 "~/dedupe.py cannot run yet; fix the first item"
  exit 1
fi
if printf '%s\n' "$facts" | grep -qE '^X [^ ]+ (124|137) '; then
  fail 2 "~/dedupe.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 3 "~/dedupe.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 4 "~/dedupe.py did not finish in time, so it has no exit code"
  exit 1
fi
# grp ITEM TIP KEY WHAT WANT ...: every run must print exactly its answer (/ separates the lines of WANT)
grp() {
  item=$1; tip=$2; shift 2
  bad=
  while [ $# -ge 3 ]; do
    x "$1"
    if [ "$r" = T ]; then bad=$(slow "$2"); tip="make it finish quickly"; break; fi
    want=$(printf '%s' "$3" | tr '/' '\n')
    if [ "$got" != "$want" ]; then
      w=$3; [ -n "$w" ] || w=nothing
      bad="$2 should print $w, it printed $(shown)"; break
    fi
    shift 3
  done
  if [ -n "$bad" ]; then fail "$item" "$bad; $tip"; else pass "$item"; fi
}
# codes ITEM TIP KEY WHAT ...: every run must exit with code 0
codes() {
  item=$1; tip=$2; shift 2
  bad=
  while [ $# -ge 2 ]; do
    x "$1"
    if [ "$r" = T ]; then bad=$(slow "$2"); tip="make it finish quickly"; break; fi
    if [ "$r" != 0 ]; then bad="$2 did not finish cleanly (exit code $r)"; break; fi
    shift 2
  done
  if [ -n "$bad" ]; then fail "$item" "$bad; $tip"; else pass "$item"; fi
}
grp 2 "keep the first time you see each word, in the original order: loop over sys.argv[1:] and add a word to a result list only if it is not there yet (a set remembers what you saw; sorting the words loses the order); print the words on one line separated by single spaces" \
  d1 "python3 ~/dedupe.py pear apple pear fig apple" "pear apple fig" \
  d2 "python3 ~/dedupe.py b a b a c" "b a c" \
  d6 "python3 ~/dedupe.py 9 3 9 1 3 7" "9 3 1 7" \
  d7 "python3 ~/dedupe.py kiwi date kiwi banana cherry date apple" "kiwi date banana cherry apple"
grp 3 "a word that is already unique stays, one argument gives that argument, and a word repeated again and again is printed once" \
  d3 "python3 ~/dedupe.py x" "x" \
  d4 "python3 ~/dedupe.py q r s" "q r s" \
  d5 "python3 ~/dedupe.py zed zed zed" "zed"
codes 4 "print the words and let the script end normally" \
  d1 "python3 ~/dedupe.py pear apple pear fig apple" d2 "python3 ~/dedupe.py b a b a c" \
  d3 "python3 ~/dedupe.py x" d4 "python3 ~/dedupe.py q r s" d5 "python3 ~/dedupe.py zed zed zed" \
  d6 "python3 ~/dedupe.py 9 3 9 1 3 7" d7 "python3 ~/dedupe.py kiwi date kiwi banana cherry date apple"
exit $rc
