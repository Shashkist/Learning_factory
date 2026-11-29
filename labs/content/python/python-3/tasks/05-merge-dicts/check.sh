#!/bin/sh
# Task 05-merge-dicts: ~/merge.py A B merges two dicts written k=v,k=v, the second one wins.
# The student's script runs only as student (never as root), through python3 -B, on argument pairs
# that are not all in the task text, with no stdin, a 4 s limit per run and the output capped inside
# the pipe; the first run that hangs ends the runs, and after 9 s no new run starts (the manager
# stops a check at 20 s). Nothing is written in the student's home. The student side prints facts
# (output as base64), root decides (D52, D191).
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
S=/home/student/merge.py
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
run m1 "$S" a=1,b=2 b=3,c=4
run m2 "$S" x=1 y=2
run m3 "$S" k=old,m=1 k=new
run m4 "$S" q=1,p=2 p=9,r=7
run m5 "$S" n=10 n=2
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
  fail 1 "the file ~/merge.py does not exist; create it with nano ~/merge.py"
  fail 2 "~/merge.py cannot run yet; fix the first item"
  fail 3 "~/merge.py cannot run yet; fix the first item"
  fail 4 "~/merge.py cannot run yet; fix the first item"
  exit 1
fi
if printf '%s\n' "$facts" | grep -qE '^X [^ ]+ (124|137) '; then
  fail 2 "~/merge.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 3 "~/merge.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 4 "~/merge.py did not finish in time, so it has no exit code"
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
grp 2 "turn each argument into a dict (split at the commas, then at the first =), merge with {**a, **b} (the second dict wins on a shared key), and print the pairs as k=v separated by commas" \
  m1 "python3 ~/merge.py a=1,b=2 b=3,c=4" "a=1,b=3,c=4" \
  m3 "python3 ~/merge.py k=old,m=1 k=new" "k=new,m=1" \
  m5 "python3 ~/merge.py n=10 n=2" "n=2"
grp 3 "keep the order a dict merge gives, the keys of the first dict first and then the new keys of the second: do not sort the keys, and do not put the second dict first" \
  m2 "python3 ~/merge.py x=1 y=2" "x=1,y=2" \
  m4 "python3 ~/merge.py q=1,p=2 p=9,r=7" "q=1,p=9,r=7"
codes 4 "print the merged pairs and let the script end normally" \
  m1 "python3 ~/merge.py a=1,b=2 b=3,c=4" m2 "python3 ~/merge.py x=1 y=2" m3 "python3 ~/merge.py k=old,m=1 k=new" \
  m4 "python3 ~/merge.py q=1,p=2 p=9,r=7" m5 "python3 ~/merge.py n=10 n=2"
exit $rc
