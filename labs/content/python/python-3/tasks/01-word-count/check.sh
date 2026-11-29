#!/bin/sh
# Task 01-word-count: ~/wordcount.py FILE prints the most common word of FILE.
# The student's script runs only as student (never as root), through python3 -B, on files that the
# check makes itself in a temp folder (they are in no task text), with no stdin, a 4 s limit per run
# and the output capped inside the pipe; the first run that hangs ends the runs, and after 9 s no new
# run starts (the manager stops a check at 20 s). Nothing is written in the student's home. The
# student side prints facts (output as base64), root decides (D52, D191).
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
S=/home/student/wordcount.py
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
printf 'the cat saw the dog and the bird\nthe end\n' >"$d/w1"
printf 'zebra apple apple zebra mango apple' >"$d/w2"
printf 'solo\n' >"$d/w3"
printf 'kiwi\nplum kiwi\n\nplum kiwi\n\n' >"$d/w4"
printf 'aa bb aa\ncc cc cc cc\ndd\n' >"$d/w5"
printf 'x y z\ny z\nz\n' >"$d/w6"
for k in w1 w2 w3 w4 w5 w6; do run $k "$S" "$d/$k"; done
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
  fail 1 "the file ~/wordcount.py does not exist; create it with nano ~/wordcount.py"
  fail 2 "~/wordcount.py cannot run yet; fix the first item"
  fail 3 "~/wordcount.py cannot run yet; fix the first item"
  fail 4 "~/wordcount.py cannot run yet; fix the first item"
  exit 1
fi
if printf '%s\n' "$facts" | grep -qE '^X [^ ]+ (124|137) '; then
  fail 2 "~/wordcount.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 3 "~/wordcount.py ran for more than 4 seconds; it should do its job and stop, not wait for input or loop forever"
  fail 4 "~/wordcount.py did not finish in time, so it has no exit code"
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
grp 2 "count with a dict and pick the word with the highest count: counts[w] = counts.get(w, 0) + 1, then max(counts, key=counts.get); print the word only, not the count" \
  w1 "python3 ~/wordcount.py on a file with the lines 'the cat saw the dog and the bird' and 'the end'" "the" \
  w2 "python3 ~/wordcount.py on a file with the single line 'zebra apple apple zebra mango apple'" "apple"
grp 3 "read the whole file with open(sys.argv[1]).read().split(), so every line counts and blank lines do no harm; the answer is the word that appears most, not the first, the longest or the last alphabetically" \
  w3 "python3 ~/wordcount.py on a file with one word, solo," "solo" \
  w4 "python3 ~/wordcount.py on a file with blank lines and the words kiwi (3 times) and plum (2 times)" "kiwi" \
  w5 "python3 ~/wordcount.py on a file where cc appears 4 times on its own line" "cc" \
  w6 "python3 ~/wordcount.py on a file with the lines 'x y z', 'y z' and 'z'" "z"
codes 4 "print the word and let the script end normally" \
  w1 "python3 ~/wordcount.py on the first test file" w2 "python3 ~/wordcount.py on the second test file" \
  w3 "python3 ~/wordcount.py on the one-word file" w4 "python3 ~/wordcount.py on the file with blank lines" \
  w5 "python3 ~/wordcount.py on the fifth test file" w6 "python3 ~/wordcount.py on the sixth test file"
exit $rc
