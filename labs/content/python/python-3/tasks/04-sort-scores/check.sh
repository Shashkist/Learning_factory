#!/bin/sh
# Task 04-sort-scores: ~/scores.py N:S... prints `name score` lines, highest score first.
# The student's script runs only as student (never as root), through python3 -B, on argument lists
# that are not all in the task text, with no stdin, a 4 s limit per run and the output capped inside
# the pipe; the first run that hangs ends the runs, and after 9 s no new run starts (the manager
# stops a check at 20 s). Nothing is written in the student's home. The student side prints facts
# (output as base64), root decides (D52, D191).
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
S=/home/student/scores.py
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
run s0 "$S" dana:70 omer:95 noa:80
run s1 "$S" x:10 y:9 z:100
run s2 "$S" a:1
run s3 "$S" p:-5 q:0 r:-10
run s4 "$S" tom:12 eve:7 sam:31 ann:25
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
  fail 1 "the file ~/scores.py does not exist; create it with nano ~/scores.py"
  fail 2 "~/scores.py cannot run yet; fix the first item"
  fail 3 "~/scores.py cannot run yet; fix the first item"
  fail 4 "~/scores.py cannot run yet; fix the first item"
  exit 1
fi
if printf '%s\n' "$facts" | grep -qE '^X [^ ]+ (124|137) '; then
  fail 2 "~/scores.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 3 "~/scores.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 4 "~/scores.py did not finish in time, so it has no exit code"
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
grp 2 "split each argument at the colon into a (name, score) tuple, sort the tuples by the score with key=lambda t: t[1] and reverse=True, and print one line per tuple as: name score" \
  s0 "python3 ~/scores.py dana:70 omer:95 noa:80" "omer 95/noa 80/dana 70" \
  s4 "python3 ~/scores.py tom:12 eve:7 sam:31 ann:25" "sam 31/ann 25/tom 12/eve 7"
grp 3 "turn the score into a number with int() before you sort (as text 9 is bigger than 100), negative scores are lower than 0, and a single pair is printed as it is" \
  s1 "python3 ~/scores.py x:10 y:9 z:100" "z 100/x 10/y 9" \
  s2 "python3 ~/scores.py a:1" "a 1" \
  s3 "python3 ~/scores.py p:-5 q:0 r:-10" "q 0/p -5/r -10"
codes 4 "print the lines and let the script end normally" \
  s0 "python3 ~/scores.py dana:70 omer:95 noa:80" s1 "python3 ~/scores.py x:10 y:9 z:100" \
  s2 "python3 ~/scores.py a:1" s3 "python3 ~/scores.py p:-5 q:0 r:-10" \
  s4 "python3 ~/scores.py tom:12 eve:7 sam:31 ann:25"
exit $rc
