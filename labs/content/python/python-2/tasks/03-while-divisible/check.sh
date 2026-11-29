#!/bin/sh
# Task 03-while-divisible: ~/divisible.py A B prints the smallest positive whole number both A and B divide.
# The student's script runs only as student (never as root), through python3, on several pairs (one is
# the example in the task text, the others are not), with no stdin and a 4 s limit per run. Its output
# is cut at 64 KB inside the producing pipeline (head -c), and the reader is bounded too (a background
# process holding the pipe cannot stall the check), so an endless or huge output cannot grow
# anything. The first run that hangs ends the runs, and after 9 s no new run starts (the manager stops a
# check at 20 s). Nothing is written in the student's home. The student side prints facts, root decides
# (D52, D191). The student's python gets a 96 MB address-space limit (ulimit -v), so a huge string fails
# fast instead of exhausting the lab's memory, and root prints a line for every item even when the reader
# printed nothing.
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
S=/home/student/divisible.py
dead=0
t0=$(date +%s)
run() {
  k=$1; shift
  if [ "$dead" = 1 ]; then printf 'X %s TO 0 \n' "$k"; return; fi
  if [ $(( $(date +%s) - t0 )) -ge 9 ]; then printf 'X %s T 0 \n' "$k"; return; fi
  rm -f "$d/rc"
  # the exit code is written by the inner sh, so a real timeout (no file) is told from sys.exit(124)
  timeout -k 1 4 sh -c 'ulimit -v 98304 2>/dev/null; python3 -s -B "$@" </dev/null 2>/dev/null; echo $? >"$0"' "$d/rc" "$S" "$@" | timeout -k 1 5 stdbuf -o0 head -c 65536 >"$d/o"
  rc=$(head -c 4 "$d/rc" 2>/dev/null | tr -dc '0-9')
  [ -n "$rc" ] || { rc=TO; dead=1; }
  printf 'X %s %s %s %s\n' "$k" "$rc" "$(wc -c <"$d/o")" "$(head -c 1000 "$d/o" | tr '\n\000' '|?')"
}
if [ -f "$S" ]; then echo "S ok"; else echo "S missing"; fi
if [ -f "$S" ]; then
  run 7_5 7 5
  run 4_6 4 6
  run 3_9 3 9
  run 8_12 8 12
  run 13_11 13 11
  run 1_1 1 1
  run 12_18 12 18
fi
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# x KEY: r = exit code (- when there is no fact, TO for a real timeout, T when it was not run), sz = bytes printed, o = the lines, joined with |
x() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  r=${g%% *}; g=${g#* }; sz=${g%% *}; o=${g#* }
  [ -n "$r" ] || { r=-; sz=0; o=; }
  case $r in [0-9]|[0-9][0-9]|[0-9][0-9][0-9]|TO|T|-) ;; *) r='?';; esac
  case $sz in ''|*[!0-9]*) sz=0;; esac
  case $o in ''|*'|') ;; *) o="$o|" ;; esac
}
# shown: what the script printed, as one short safe line
shown() {
  w=$(printf '%s' "$o" | tr -c '[:print:]' '?' | sed 's/PASS/.../g; s/FAIL/.../g; s/|$//; s/|/ \/ /g; s/^ *//; s/ *$//' | cut -c1-40)
  [ -n "$w" ] || w=nothing
  printf '%s' "$w"
}
slow() { printf '%s' "the check ran out of time before it could try $1: the script is too slow, each run should take well under a second"; }
# grp ITEM ARGS1 WANT1 ARGS2 WANT2 ...: every run must print exactly its answer
grp() {
  item=$1; shift
  tip="the smallest positive number that both numbers divide: start n at 1 and, in a while loop, add 1 to n until n % a == 0 and n % b == 0 (the arguments are strings, so use int())"
  bad=
  while [ $# -ge 2 ]; do
    x "$(printf '%s' "$1" | tr ' ' _)"
    if [ "$r" = T ]; then bad=$(slow "python3 ~/divisible.py $1"); tip="make it finish quickly"; break; fi
    if [ "$sz" -ge 65536 ]; then bad="python3 ~/divisible.py $1 printed far too much; it should print one number and stop"; tip="print the answer once, after the loop"; break; fi
    if [ "$o" != "$2|" ]; then
      bad="python3 ~/divisible.py $1 should print $2, it printed $(shown)"
      if [ "$(shown)" = nothing ]; then
        if [ "$r" = 0 ]; then
          tip="it printed nothing: did you forget print(...)? run python3 ~/divisible.py $1 yourself and look at what it shows"
        else
          tip="it printed nothing and stopped with an error: run python3 ~/divisible.py $1 yourself and read the error"
        fi
      fi
      break
    fi
    shift 2
  done
  if [ -n "$bad" ]; then fail "$item" "$bad; $tip"; else pass "$item"; fi
}
# codes ITEM ARGS...: every run must exit with code 0
codes() {
  item=$1; shift
  tip="print the number and let the script end normally"
  bad=
  for a in "$@"; do
    x "$(printf '%s' "$a" | tr ' ' _)"
    if [ "$r" = T ]; then bad=$(slow "python3 ~/divisible.py $a"); tip="make it finish quickly"; break; fi
    if [ "$r" != 0 ]; then bad="python3 ~/divisible.py $a did not finish cleanly (exit code $r)"; break; fi
  done
  if [ -n "$bad" ]; then fail "$item" "$bad; $tip"; else pass "$item"; fi
}

st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
[ -n "$st" ] || { for i in 1 2 3; do fail $i "the check could not run this time; run it again"; done; exit 1; }
if [ "$st" = ok ]; then
  pass 1
else
  fail 1 "the file ~/divisible.py does not exist; create it with nano ~/divisible.py"
  fail 2 "~/divisible.py cannot run yet; fix the first item"
  fail 3 "~/divisible.py cannot run yet; fix the first item"
  exit 1
fi
if printf '%s\n' "$facts" | grep -qE '^X [^ ]+ TO '; then
  fail 2 "~/divisible.py ran for more than 4 seconds; it should print one line and stop, not loop forever or wait for input"
  fail 3 "~/divisible.py did not finish in time, so it has no exit code"
  exit 1
fi
grp 2 "7 5" "35" "4 6" "12" "3 9" "9" "8 12" "24" "13 11" "143" "1 1" "1" "12 18" "36"
codes 3 "7 5" "4 6" "3 9" "8 12" "13 11" "1 1" "12 18"
exit $rc
