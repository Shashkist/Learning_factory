#!/bin/sh
# Task 03-common-names: ~/common.py F1 F2 prints the names that are in both files, sorted.
# The student's script runs only as student (never as root), through python3 -B, on files that the
# check makes itself in a temp folder (they are in no task text), with no stdin, a 4 s limit per run
# and the output capped inside the pipe; the first run that hangs ends the runs, and after 9 s no new
# run starts (the manager stops a check at 20 s). Nothing is written in the student's home. The
# student side prints facts (output as base64), root decides (D52, D191).
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
S=/home/student/common.py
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
printf 'dana\nomer\nnoa\nriv\n' >"$d/a1"
printf 'riv\ndana\nlior\n' >"$d/b1"
printf 'alef\nbet\n' >"$d/a2"
printf 'gimel\ndalet\n' >"$d/b2"
printf 'tal\ntal\nOren\n\n' >"$d/a3"
printf 'oren\nTal\ntal\n\n' >"$d/b3"
printf 'yoni\namir\nzoe\nbo\n' >"$d/a4"
printf 'zoe\nbo\namir\n' >"$d/b4"
printf 'ada\nbob\ncy\ndan\neli\nfay\ngus\nhal\nivy\n' >"$d/a5"
printf 'gus\nhal\nada\nfay\ncy\nivy\nbob\nzed\n' >"$d/b5"
printf 'nia\nmo\nlu\nkai\njo\nik\nhu\nga\nfe\n' >"$d/a6"
printf 'ga\nhu\nik\njo\nkai\nlu\nmo\npi\n' >"$d/b6"
for n in 1 2 3 4 5 6; do run c$n "$S" "$d/a$n" "$d/b$n"; done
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
  fail 1 "the file ~/common.py does not exist; create it with nano ~/common.py"
  fail 2 "~/common.py cannot run yet; fix the first item"
  fail 3 "~/common.py cannot run yet; fix the first item"
  fail 4 "~/common.py cannot run yet; fix the first item"
  exit 1
fi
if printf '%s\n' "$facts" | grep -qE '^X [^ ]+ (124|137) '; then
  fail 2 "~/common.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 3 "~/common.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 4 "~/common.py did not finish in time, so it has no exit code"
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
grp 2 "read each file into a set of names and use the & operator (set intersection); print the result sorted, one name per line: for n in sorted(a & b): print(n)" \
  c1 "python3 ~/common.py on two files, one with dana, omer, noa, riv and one with riv, dana, lior" "dana/riv" \
  c4 "python3 ~/common.py on two files, one with yoni, amir, zoe, bo and one with zoe, bo, amir" "amir/bo/zoe" \
  c5 "python3 ~/common.py on two files with seven names in common (ada, bob, cy, fay, gus, hal, ivy)" "ada/bob/cy/fay/gus/hal/ivy" \
  c6 "python3 ~/common.py on two files with seven other names in common (ga, hu, ik, jo, kai, lu, mo)" "ga/hu/ik/jo/kai/lu/mo"
grp 3 "names that are in only one file are not printed, a name that repeats is printed once, upper and lower case letters are different names (Tal is not tal), and a blank line is not a name: strip each line and skip the empty ones" \
  c2 "python3 ~/common.py on two files with no name in common" "" \
  c3 "python3 ~/common.py on a file with tal (twice), Oren and a blank line, and a file with oren, Tal, tal and a blank line" "tal"
codes 4 "print the names and let the script end normally" \
  c1 "python3 ~/common.py on the first pair of test files" c2 "python3 ~/common.py on two files with nothing in common" \
  c3 "python3 ~/common.py on files with repeated names and blank lines" c4 "python3 ~/common.py on the fourth pair of test files" \
  c5 "python3 ~/common.py on the fifth pair of test files" c6 "python3 ~/common.py on the sixth pair of test files"
exit $rc
