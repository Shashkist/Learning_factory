#!/bin/sh
# Task 01-safe-div: ~/safe_div.py A B prints A / B, or `cannot divide by zero` when B is 0.
# The student's script runs only as student (never as root), through python3 -s -B, in a scratch
# folder that is also its HOME and that the check removes (the student's home is never touched), on
# numbers that are in no task text, with no stdin. Every run has a 3 s limit, its output and its stderr
# are capped inside the producing pipeline (head -c) and each reader is bounded too, so a background
# child that keeps the pipe open cannot stall the check; one shared time budget covers all runs (the
# first run that hangs ends the runs, after 7 s no new run starts; the manager stops a check at 20 s).
# The student side prints facts (exit code, size of stderr, the output as base64), root decides and the
# student's text only reaches the hints through printf '%s' with non-printable characters replaced
# (D52, D191).
set -f
facts=$(timeout -k 1 14 su student -s /bin/sh -c '/bin/sh -s' <<'READER'
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
HOME=$d; export HOME
PYTHONDONTWRITEBYTECODE=1; export PYTHONDONTWRITEBYTECODE
unset PYTHONPATH PYTHONSTARTUP PYTHONHOME PYTHONUSERBASE
cd "$d" || exit 0
S=/home/student/safe_div.py
dead=0
t0=$(date +%s)
run() {
  k=$1; shift
  if [ "$dead" = 1 ]; then printf 'X %s T 0 \n' "$k"; return; fi
  if [ $(( $(date +%s) - t0 )) -ge 7 ]; then printf 'X %s B 0 \n' "$k"; return; fi
  rm -f "$d/o" "$d/e" "$d/rc"
  { { timeout -k 1 3 sh -c 'ulimit -v 98304 2>/dev/null; exec python3 -s -B "$@"' sh "$@" </dev/null 2>&3; timeout -k 1 1 sh -c 'echo "$1" >"$2"' sh "$?" "$d/rc"; } | timeout -k 1 5 sh -c 'exec stdbuf -o0 head -c 16384 >"$1"' sh "$d/o"; } 3>&1 | timeout -k 1 5 sh -c 'exec stdbuf -o0 head -c 4096 >"$1"' sh "$d/e"
  if [ ! -f "$d/o" ] || [ ! -f "$d/e" ] || [ ! -f "$d/rc" ]; then rm -f "$d/o" "$d/e" "$d/rc"; printf 'X %s 1 1 \n' "$k"; return; fi
  rc=$(timeout -k 1 1 head -c 8 "$d/rc" 2>/dev/null)
  case $rc in 124|137) dead=1; rc=T;; esac
  case $rc in T) ;; ''|*[!0-9]*|????*) rc=1;; esac
  ne=$(timeout -k 1 1 wc -c "$d/e" 2>/dev/null | cut -d' ' -f1)
  printf 'X %s %s %s %s\n' "$k" "${rc:-1}" "${ne:-1}" "$(timeout -k 1 1 base64 -w0 "$d/o" 2>/dev/null)"
}
if [ -L "$S" ]; then echo "S link"
elif [ ! -e "$S" ]; then echo "S missing"
elif [ ! -f "$S" ]; then echo "S notfile"
elif [ ! -r "$S" ]; then echo "S unreadable"
elif [ "$(wc -c <"$S")" -gt 65536 ]; then echo "S big"
else echo "S ok"
fi
if [ -f "$S" ] && [ ! -L "$S" ] && [ -r "$S" ] && [ "$(wc -c <"$S")" -le 65536 ]; then
  run d1 "$S" 9 4
  run d2 "$S" -15 6
  run d3 "$S" 0 7
  run d4 "$S" 1 8
  run d5 "$S" -8 -2
  run d6 "$S" 22 7
  run d7 "$S" 7 -2
  run d8 "$S" 2 3
  run z1 "$S" 5 0
  run z2 "$S" 0 0
  run z3 "$S" -3 0
fi
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
# fail ITEM TEXT [TIP]: TEXT is cut first, so "TEXT; TIP" never passes 300 characters (MAX_HINT, D213)
fail() {
  fh=$2
  if [ -n "$3" ]; then
    room=$((298 - ${#3})); [ "$room" -ge 1 ] || room=1
    fh="$(printf '%s' "$2" | cut -c1-"$room"); $3"
  fi
  printf 'FAIL %s %s\n' "$1" "$(printf '%s' "$fh" | cut -c1-300)"; rc=1
}
# x KEY: r = exit code of that run (- unknown, T hang, B no time left), n = bytes on stderr,
# got = what it printed (trailing blanks trimmed)
x() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  [ -n "$g" ] || g='- 0 '
  r=${g%% *}; g=${g#* }; n=${g%% *}; b=${g#* }
  case $r in T|B|-) ;; ''|*[!0-9]*|????*) r=1;; esac
  case $n in ''|*[!0-9]*) n=1;; esac
  got=$(printf '%s' "$b" | base64 -d 2>/dev/null | head -c 16384 | sed 's/[[:space:]]*$//')
}
# shown: what the script printed, as one short safe line
shown() {
  if [ "$(printf '%s' "$got" | wc -c)" -gt 200 ]; then printf '%s' "a very long text"; return; fi
  w=$(printf '%s' "$got" | tr '\n' '/' | tr -c '[:print:]' '?' | sed 's/\(.\)\1\{9,\}/\1\1\1.../g' | cut -c1-40)
  [ -n "$w" ] || w=nothing
  printf '%s' "$w"
}
# judge KEY WHAT WANT: sets bad (empty when the run is fine)
judge() {
  x "$1"; bad=
  case $r in
    T) bad="$2 ran for more than 3 seconds; it should do its job and stop, not wait for input or loop forever"; return;;
    B) bad="the check ran out of time before it could try $2; the script is too slow, each run should take well under a second"; return;;
    -) bad="the check got no answer for $2; fix the first item"; return;;
  esac
  if [ "$got" != "$3" ]; then
    if [ "$r" != 0 ]; then bad="$2 stopped with exit code $r and printed $(shown); run it yourself to see the error"
    elif [ -z "$got" ]; then bad="$2 printed nothing; did you forget print?"
    else bad="$2 should print $3, it printed $(shown)"; fi
    return
  fi
}
# outs ITEM TIP KEY WHAT WANT ...: every run must print exactly its answer
outs() {
  item=$1; tip=$2; shift 2
  bad=
  while [ $# -ge 3 ]; do
    judge "$1" "$2" "$3"
    [ -n "$bad" ] && break
    shift 3
  done
  if [ -n "$bad" ]; then fail "$item" "$bad" "$tip"; else pass "$item"; fi
}
# clean ITEM TIP KEY WHAT ...: every run must exit with code 0 and write nothing to stderr
clean() {
  item=$1; tip=$2; shift 2
  bad=
  while [ $# -ge 2 ]; do
    x "$1"
    case $r in
      T) bad="$2 ran for more than 3 seconds"; break;;
      B) bad="the check ran out of time before it could try $2; the script is too slow"; break;;
      -) bad="the check got no answer for $2"; break;;
      0) ;;
      *) bad="$2 did not finish cleanly (exit code $r)"; break;;
    esac
    if [ "$n" != 0 ]; then bad="$2 wrote to stderr, as a traceback or an error message does"; break; fi
    shift 2
  done
  if [ -n "$bad" ]; then fail "$item" "$bad" "$tip"; else pass "$item"; fi
}
st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
case $st in
  ok) pass 1;;
  link) fail 1 "~/safe_div.py is a link; it must be a regular file with your code in it"
    h="~/safe_div.py cannot be used yet; fix the first item";;
  notfile) fail 1 "~/safe_div.py is not a regular file; it must be a file with your code in it"
    h="~/safe_div.py cannot be used yet; fix the first item";;
  unreadable) fail 1 "~/safe_div.py cannot be read; check the permissions with ls -l ~/safe_div.py"
    h="~/safe_div.py cannot be used yet; fix the first item";;
  big) fail 1 "~/safe_div.py is far too big for this task (over 64 KiB); a script that divides two numbers is a few lines"
    h="~/safe_div.py cannot be used yet; fix the first item";;
  *) fail 1 "the file ~/safe_div.py does not exist; create it with nano ~/safe_div.py"
    h="~/safe_div.py cannot run yet; fix the first item";;
esac
if [ "$st" != ok ]; then
  fail 2 "$h"
  fail 3 "$h"
  fail 4 "$h"
  exit 1
fi
outs 2 "divide with / and print the result as it is: print(a / b) gives 2.25 for 9 and 4, also for negative numbers; do not use // and do not round" \
  d1 "python3 ~/safe_div.py 9 4" "2.25" \
  d2 "python3 ~/safe_div.py -15 6" "-2.5" \
  d3 "python3 ~/safe_div.py 0 7" "0.0" \
  d4 "python3 ~/safe_div.py 1 8" "0.125" \
  d5 "python3 ~/safe_div.py -8 -2" "4.0" \
  d6 "python3 ~/safe_div.py 22 7" "3.142857142857143" \
  d7 "python3 ~/safe_div.py 7 -2" "-3.5" \
  d8 "python3 ~/safe_div.py 2 3" "0.6666666666666666"
outs 3 "when the second number is 0, print exactly cannot divide by zero (lower case, no full stop), not on stderr; handle ZeroDivisionError" \
  z1 "python3 ~/safe_div.py 5 0" "cannot divide by zero" \
  z2 "python3 ~/safe_div.py 0 0" "cannot divide by zero" \
  z3 "python3 ~/safe_div.py -3 0" "cannot divide by zero"
clean 4 "put the division in a try block and handle ZeroDivisionError in an except block, so the script ends normally" \
  d1 "python3 ~/safe_div.py 9 4" d2 "python3 ~/safe_div.py -15 6" d3 "python3 ~/safe_div.py 0 7" \
  d4 "python3 ~/safe_div.py 1 8" d5 "python3 ~/safe_div.py -8 -2" d6 "python3 ~/safe_div.py 22 7" \
  d7 "python3 ~/safe_div.py 7 -2" d8 "python3 ~/safe_div.py 2 3" z1 "python3 ~/safe_div.py 5 0" \
  z2 "python3 ~/safe_div.py 0 0" z3 "python3 ~/safe_div.py -3 0"
exit $rc
