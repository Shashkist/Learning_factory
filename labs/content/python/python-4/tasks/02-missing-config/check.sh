#!/bin/sh
# Task 02-missing-config: ~/read_config.py FILE prints the first line of FILE, or `missing config`.
# The student's script runs only as student (never as root), through python3 -s -B, in a scratch
# folder that is also its HOME and that the check removes (the student's home is never touched), on
# files that the check makes itself (their names and lines are in no task text) and on names that do
# not exist, with no stdin. Every run has a 3 s limit, its output and its stderr are capped inside the
# producing pipeline (head -c) and each reader is bounded too, so a background child that keeps the
# pipe open cannot stall the check; one shared time budget covers all runs (the first run that hangs
# ends the runs, after 7 s no new run starts; the manager stops a check at 20 s). The student side
# prints facts (exit code, size of stderr, the output as base64), root decides and the student's text
# only reaches the hints through printf '%s' with non-printable characters replaced (D52, D191).
set -f
facts=$(timeout -k 1 14 su student -s /bin/sh -c '/bin/sh -s' <<'READER'
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
HOME=$d; export HOME
PYTHONDONTWRITEBYTECODE=1; export PYTHONDONTWRITEBYTECODE
unset PYTHONPATH PYTHONSTARTUP PYTHONHOME PYTHONUSERBASE
cd "$d" || exit 0
S=/home/student/read_config.py
dead=0
t0=$(date +%s)
run() {
  k=$1; shift
  if [ "$dead" = 1 ]; then printf 'X %s T 0 \n' "$k"; return; fi
  if [ $(( $(date +%s) - t0 )) -ge 7 ]; then printf 'X %s B 0 \n' "$k"; return; fi
  rm -f "$d/rc"
  { { timeout -k 1 3 python3 -s -B "$@" </dev/null 2>&3; echo $? >"$d/rc"; } | timeout -k 1 2 head -c 16384 >"$d/o"; } 3>&1 | timeout -k 1 2 head -c 4096 >"$d/e"
  rc=$(cat "$d/rc" 2>/dev/null)
  case $rc in 124|137) dead=1; rc=T;; esac
  printf 'X %s %s %s %s\n' "$k" "${rc:-1}" "$(wc -c <"$d/e" | tr -d ' ')" "$(base64 -w0 <"$d/o")"
}
if [ -L "$S" ]; then echo "S link"
elif [ ! -e "$S" ]; then echo "S missing"
elif [ ! -f "$S" ]; then echo "S notfile"
elif [ ! -r "$S" ]; then echo "S unreadable"
elif [ "$(wc -c <"$S")" -gt 65536 ]; then echo "S big"
else echo "S ok"
fi
if [ -f "$S" ] && [ ! -L "$S" ] && [ -r "$S" ] && [ "$(wc -c <"$S")" -le 65536 ]; then
  printf 'port=7001\nhost=box\nuser=ana\n' >"$d/one.cfg"
  printf 'solo-line' >"$d/two.ini"
  printf '# demo settings\nk=v\n' >"$d/three"
  printf 'alpha beta gamma\nsecond\n\nfourth\n' >"$d/four.txt"
  printf 'zz=1\nyy=2\n' >"$d/local.cfg"
  run f1 "$S" "$d/one.cfg"
  run f2 "$S" "$d/two.ini"
  run f3 "$S" "$d/three"
  run f4 "$S" "$d/four.txt"
  run f5 "$S" local.cfg
  run m1 "$S" "$d/gone.conf"
  run m2 "$S" "$d/nodir/x.txt"
  run m3 "$S" nothere
fi
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# x KEY: r = exit code of that run (- unknown, T hang, B no time left), n = bytes on stderr,
# got = what it printed (trailing blanks trimmed)
x() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  [ -n "$g" ] || g='- 0 '
  r=${g%% *}; g=${g#* }; n=${g%% *}; b=${g#* }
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
# judge KEY WHAT WANT [c]: sets bad (empty when the run is fine); c also wants a clean exit and no stderr
judge() {
  x "$1"; bad=
  case $r in
    T) bad="$2 ran for more than 3 seconds; it should do its job and stop, not wait for input or loop forever"; return;;
    B) bad="the check ran out of time before it could try $2; the script is too slow, each run should take well under a second"; return;;
    -) bad="the check got no answer for $2; fix the first item"; return;;
  esac
  if [ "$got" != "$3" ]; then
    if [ "$r" != 0 ]; then bad="$2 stopped with an error (exit code $r) and printed $(shown); run it yourself and read the error"
    elif [ -z "$got" ]; then bad="$2 printed nothing; did you forget print?"
    else bad="$2 should print $3, it printed $(shown)"; fi
    return
  fi
  if [ "$4" = c ]; then
    if [ "$r" != 0 ]; then bad="$2 printed the right answer but stopped with an error (exit code $r)"
    elif [ "$n" != 0 ]; then bad="$2 printed the right answer but also wrote to stderr; a normal run prints only its answer, with no traceback"; fi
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
  if [ -n "$bad" ]; then fail "$item" "$bad; $tip"; else pass "$item"; fi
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
  if [ -n "$bad" ]; then fail "$item" "$bad; $tip"; else pass "$item"; fi
}
st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
case $st in
  ok) pass 1;;
  link) fail 1 "~/read_config.py is a link; it must be a regular file with your code in it"
    h="~/read_config.py cannot be used yet; fix the first item";;
  notfile) fail 1 "~/read_config.py is not a regular file; it must be a file with your code in it"
    h="~/read_config.py cannot be used yet; fix the first item";;
  unreadable) fail 1 "~/read_config.py cannot be read; check the permissions with ls -l ~/read_config.py"
    h="~/read_config.py cannot be used yet; fix the first item";;
  big) fail 1 "~/read_config.py is far too big for this task (over 64 KiB); a script that shows one line is a few lines"
    h="~/read_config.py cannot be used yet; fix the first item";;
  *) fail 1 "the file ~/read_config.py does not exist; create it with nano ~/read_config.py"
    h="~/read_config.py cannot run yet; fix the first item";;
esac
if [ "$st" != ok ]; then
  fail 2 "$h"
  fail 3 "$h"
  fail 4 "$h"
  exit 1
fi
outs 2 "open the file named by sys.argv[1] (whatever its name is) and print only its first line with f.readline(), without the newline: rstrip(\"\\n\"); do not print the whole file and do not read ~/app.conf by name" \
  f1 "python3 ~/read_config.py on a file whose first line is port=7001 (it has three lines)" "port=7001" \
  f2 "python3 ~/read_config.py on a file with the single line solo-line (no newline at its end)" "solo-line" \
  f3 "python3 ~/read_config.py on a file whose first line is # demo settings" "# demo settings" \
  f4 "python3 ~/read_config.py on a file with a blank line inside" "alpha beta gamma" \
  f5 "python3 ~/read_config.py local.cfg" "zz=1"
outs 3 "when the file does not exist, print exactly missing config (lower case, no file name) with print, not on stderr; the error to handle is FileNotFoundError, and the decision is about the file, not about its name" \
  m1 "python3 ~/read_config.py on a name that does not exist (gone.conf)" "missing config" \
  m2 "python3 ~/read_config.py on a file in a folder that does not exist" "missing config" \
  m3 "python3 ~/read_config.py nothere" "missing config"
clean 4 "put open() in a try block and handle FileNotFoundError in an except block, so the script ends normally" \
  f1 "python3 ~/read_config.py on the first test file" f2 "python3 ~/read_config.py on the second test file" \
  f3 "python3 ~/read_config.py on the third test file" f4 "python3 ~/read_config.py on the fourth test file" \
  f5 "python3 ~/read_config.py local.cfg" m1 "python3 ~/read_config.py on gone.conf" \
  m2 "python3 ~/read_config.py on a missing folder" m3 "python3 ~/read_config.py nothere"
exit $rc
