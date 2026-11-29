#!/bin/sh
# Task 06-countdown-trap: ~/countdown.py N prints N down to 1, one per line, then Liftoff!
# The student's script runs only as student (never as root), through python3, on several values of N
# (one is the example in the task text, the others are not), with no stdin and a 4 s limit per run. Its
# output is cut at 64 KB inside the producing pipeline (head -c), and the reader is bounded too (a
# background process holding the pipe cannot stall the check), so an endless or huge output cannot
# grow anything. The first run that hangs ends the runs, and after 9 s no new run starts (the manager
# stops a check at 20 s). Nothing is written in the student's home. The student side prints facts, root
# decides (D52, D191). The student's python gets a 96 MB address-space limit (ulimit -v), so a huge string
# fails fast instead of exhausting the lab's memory, and root prints a line for every item even when the
# reader printed nothing.
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
S=/home/student/countdown.py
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
  run 10 10
  run 3 3
  run 1 1
  run 7 7
  run 25 25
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
# split: the numbers part of the output (nums) and whether the last line is exactly Liftoff! (lift)
split() {
  case "|$o" in
    *'|Liftoff!|') lift=1; nums="|$o"; nums=${nums%Liftoff!|}; nums=${nums#|} ;;
    *) lift=0; nums=$o ;;
  esac
}
# want N: the lines N down to 1, joined with |
want() {
  e=; i=$1
  while [ "$i" -ge 1 ]; do e="$e$i|"; i=$((i - 1)); done
}

st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
[ -n "$st" ] || { for i in 1 2 3 4; do fail $i "the check could not run this time; run it again"; done; exit 1; }
if [ "$st" = ok ]; then
  pass 1
else
  fail 1 "the file ~/countdown.py does not exist; create it with nano ~/countdown.py"
  for i in 2 3 4; do fail $i "~/countdown.py cannot run yet; fix the first item"; done
  exit 1
fi
if printf '%s\n' "$facts" | grep -qE '^X [^ ]+ TO '; then
  fail 2 "~/countdown.py ran for more than 4 seconds; it should count down, print Liftoff! and stop, not loop forever or wait for input"
  fail 3 "~/countdown.py did not finish in time, so its last line cannot be checked"
  fail 4 "~/countdown.py did not finish in time, so it has no exit code"
  exit 1
fi

# item 2: the numbers N down to 1
bad=; tip="check where the numbers start and where they stop: with range, the stop value is never included, so the last number printed is one step before it"
for n in 10 3 1 7 25; do
  x $n
  if [ "$r" = T ]; then bad=$(slow "python3 ~/countdown.py $n"); tip="make it finish quickly"; break; fi
  if [ "$sz" -ge 65536 ]; then bad="python3 ~/countdown.py $n printed far too much; it should print the numbers once and stop"; tip="print each number once, and Liftoff! at the end"; break; fi
  split; want $n
  [ "$nums" = "$e" ] && continue
  bad="python3 ~/countdown.py $n should print the numbers $n down to 1, it printed $(shown)"
  if [ "$(shown)" = nothing ] && [ "$r" = 0 ]; then
    tip="it printed nothing: did you forget print(...)? run python3 ~/countdown.py $n yourself and look at what it shows"
  elif [ "$(shown)" = nothing ]; then
    tip="it printed nothing and stopped with an error: run python3 ~/countdown.py $n yourself and read the error"
  elif [ "$nums" = "${e%1|}" ]; then
    tip="the countdown stops at 2 and the 1 is missing: the stop value of range is not included, so the sequence ends one step before it"
  elif [ "$nums" = "${e}0|" ]; then
    tip="a 0 is printed after the 1: the stop value of range is not included, so the sequence already ends one step before it"
  fi
  break
done
if [ -n "$bad" ]; then fail 2 "$bad; $tip"; else pass 2; fi

# item 3: Liftoff! is the last line
bad=
for n in 10 3 1 7 25; do
  x $n
  if [ "$r" = T ]; then bad=$(slow "python3 ~/countdown.py $n"); break; fi
  split
  if [ "$lift" != 1 ] || [ "$sz" -ge 65536 ]; then bad="python3 ~/countdown.py $n should end with the line Liftoff! and it ended with something else"; break; fi
done
if [ -n "$bad" ]; then fail 3 "$bad; print exactly Liftoff! (capital L, with the exclamation mark) once, after the countdown"; else pass 3; fi

# item 4: exit code 0
bad=
for n in 10 3 1 7 25; do
  x $n
  if [ "$r" = T ]; then bad=$(slow "python3 ~/countdown.py $n"); break; fi
  if [ "$r" != 0 ]; then bad="python3 ~/countdown.py $n did not finish cleanly (exit code $r)"; break; fi
done
if [ -n "$bad" ]; then fail 4 "$bad; print the lines and let the script end normally"; else pass 4; fi
exit $rc
