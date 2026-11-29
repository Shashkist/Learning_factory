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
  if [ "$b" != "$(printf '%s' "$3" | base64 -w0)" ] && [ "$b" != "$(printf '%s\n' "$3" | base64 -w0)" ]; then
    if [ "$r" != 0 ]; then bad="$2 stopped with exit code $r and printed $(shown); run it yourself to see the error"
    elif [ -z "$got" ]; then bad="$2 printed nothing; did you forget print?"
    elif [ "$got" = "$3" ]; then bad="$2 printed the right text with extra spaces or empty lines; print it once, with nothing else"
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
outs 2 "print only the first line of sys.argv[1], no newline: f.readline().rstrip(\"\\n\"); never read ~/app.conf by name" \
  f1 "python3 ~/read_config.py on a file whose first line is port=7001" "port=7001" \
  f2 "python3 ~/read_config.py on a one-line file without a newline" "solo-line" \
  f3 "python3 ~/read_config.py on a file whose first line is # demo settings" "# demo settings" \
  f4 "python3 ~/read_config.py on a file with a blank line inside" "alpha beta gamma" \
  f5 "python3 ~/read_config.py local.cfg" "zz=1"
outs 3 "when the file does not exist, print exactly missing config (lower case), not on stderr; catch FileNotFoundError" \
  m1 "python3 ~/read_config.py on a file that does not exist" "missing config" \
  m2 "python3 ~/read_config.py in a missing folder" "missing config" \
  m3 "python3 ~/read_config.py nothere" "missing config"
clean 4 "put open() in a try block and handle FileNotFoundError in an except block, so the script ends normally" \
  f1 "python3 ~/read_config.py on the first test file" f2 "python3 ~/read_config.py on the second test file" \
  f3 "python3 ~/read_config.py on the third test file" f4 "python3 ~/read_config.py on the fourth test file" \
  f5 "python3 ~/read_config.py local.cfg" m1 "python3 ~/read_config.py on gone.conf" \
  m2 "python3 ~/read_config.py on a missing folder" m3 "python3 ~/read_config.py nothere"
exit $rc
