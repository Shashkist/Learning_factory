#!/bin/sh
# Task 04-venv: ~/proj/.venv is a real virtual environment and ~/proj/report.txt was written by this
# lab's report.py running under that environment's python.
# State only, and one bounded run. The student side (as student, never as root) prints facts: whether
# the folder, pyvenv.cfg, bin/activate and a site-packages folder are there (links and special files
# do not count), what the environment's python says its prefix is (one run in a scratch folder that is
# also its HOME and that the check removes, python -s -B, no stdin, 3 s limit, output and stderr
# capped inside the producing pipeline with head -c and each reader bounded, one shared time budget),
# the report text (regular file, at most 8 KiB, as base64) and the checksum of report.py (regular
# file, at most 64 KiB). Root decides: it compares the checksum of report.py with the one that setup
# stored, and recomputes the proof line of the report from the value that setup picked; both are kept
# in /var/lib/lf-lab, a root-only folder, so a report.txt that was typed by hand, edited, replayed by
# another script or left from an earlier setup does not count. The student's text only reaches the
# hints through printf '%s' with non-printable characters replaced (D52, D191).
set -f
PROJ=/home/student/proj
facts=$(timeout -k 1 14 su student -s /bin/sh -c '/bin/sh -s' <<'READER'
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
HOME=$d; export HOME
PYTHONDONTWRITEBYTECODE=1; export PYTHONDONTWRITEBYTECODE
unset PYTHONPATH PYTHONSTARTUP PYTHONHOME PYTHONUSERBASE
cd "$d" || exit 0
P=/home/student/proj
V=$P/.venv
dead=0
t0=$(date +%s)
run() {
  k=$1; shift
  if [ "$dead" = 1 ]; then printf 'X %s T 0 \n' "$k"; return; fi
  if [ $(( $(date +%s) - t0 )) -ge 7 ]; then printf 'X %s B 0 \n' "$k"; return; fi
  rm -f "$d/o" "$d/e" "$d/rc"
  { { timeout -k 1 3 "$@" </dev/null 2>&3; timeout -k 1 1 sh -c 'echo "$1" >"$2"' sh "$?" "$d/rc"; } | timeout -k 1 5 sh -c 'exec stdbuf -o0 head -c 16384 >"$1"' sh "$d/o"; } 3>&1 | timeout -k 1 5 sh -c 'exec stdbuf -o0 head -c 4096 >"$1"' sh "$d/e"
  if [ ! -f "$d/o" ] || [ ! -f "$d/e" ] || [ ! -f "$d/rc" ]; then rm -f "$d/o" "$d/e" "$d/rc"; printf 'X %s 1 1 \n' "$k"; return; fi
  rc=$(timeout -k 1 1 head -c 8 "$d/rc" 2>/dev/null)
  case $rc in 124|137) dead=1; rc=T;; esac
  case $rc in T) ;; ''|*[!0-9]*|????*) rc=1;; esac
  ne=$(timeout -k 1 1 wc -c "$d/e" 2>/dev/null | cut -d' ' -f1)
  printf 'X %s %s %s %s\n' "$k" "${rc:-1}" "${ne:-1}" "$(timeout -k 1 1 base64 -w0 "$d/o" 2>/dev/null)"
}
state() {
  if [ -L "$2" ]; then echo "S $1 link"
  elif [ ! -e "$2" ]; then echo "S $1 missing"
  elif [ ! -f "$2" ]; then echo "S $1 notfile"
  elif [ ! -r "$2" ]; then echo "S $1 unreadable"
  elif [ "$(wc -c <"$2")" -gt "$3" ]; then echo "S $1 big"
  else echo "S $1 ok"
  fi
}
if [ -L "$V" ]; then echo "S venv link"
elif [ -d "$V" ]; then echo "S venv ok"
elif [ -e "$V" ]; then echo "S venv notdir"
else echo "S venv missing"
fi
if [ -d "$V" ] && [ ! -L "$V" ]; then
  if [ -f "$V/pyvenv.cfg" ] && [ ! -L "$V/pyvenv.cfg" ]; then echo "S cfg ok"; else echo "S cfg no"; fi
  if [ -f "$V/bin/activate" ] && [ ! -L "$V/bin/activate" ]; then echo "S act ok"; else echo "S act no"; fi
  sp=no
  for q in "$V"/lib/python3*/site-packages; do
    if [ -d "$q" ] && [ ! -L "$q" ]; then sp=ok; fi
  done
  echo "S sp $sp"
  if [ -x "$V/bin/python" ]; then
    echo "S py ok"
    run pr "$V/bin/python" -s -B -c 'import sys; print("P", sys.prefix); print("B", sys.base_prefix)'
  else
    echo "S py no"
  fi
fi
rs=$(state rep "$P/report.txt" 8192)
echo "$rs"
if [ "$rs" = "S rep ok" ]; then echo "R $(head -c 8192 "$P/report.txt" | base64 -w0)"; fi
ps=$(state rpy "$P/report.py" 65536)
echo "$ps"
if [ "$ps" = "S rpy ok" ]; then echo "H $(sha256sum <"$P/report.py" | cut -d' ' -f1)"; fi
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
fact() { printf '%s\n' "$facts" | sed -n "s/^$1 //p" | head -n 1; }
# safe TEXT: a short single line that is safe to show
safe() { printf '%s' "$1" | head -c 200 | tr '\n' '/' | tr -c '[:print:]' '?' | sed 's/\(.\)\1\{9,\}/\1\1\1.../g' | cut -c1-60; }
# norm: a path without ./ parts and double slashes
norm() { sed -e 's#/\./#/#g' -e 's#//*#/#g'; }
venv=$(fact 'S venv')
cfg=$(fact 'S cfg')
act=$(fact 'S act')
sp=$(fact 'S sp')
py=$(fact 'S py')
rep=$(fact 'S rep')
rpy=$(fact 'S rpy')
# item 1: the folder is a real environment
ok1=0
case $venv in
  ok)
    if [ "$cfg" != ok ]; then
      fail 1 "~/proj/.venv has no pyvenv.cfg, so python3 -m venv did not make it; remove it with rm -rf ~/proj/.venv and create it again from ~/proj with python3 -m venv .venv"
    elif [ "$act" != ok ]; then
      fail 1 "~/proj/.venv has no bin/activate, so python3 -m venv did not make it; remove it with rm -rf ~/proj/.venv and create it again from ~/proj with python3 -m venv .venv"
    elif [ "$sp" != ok ]; then
      fail 1 "~/proj/.venv has no lib/python3.x/site-packages folder, so it is not a complete environment; remove it with rm -rf ~/proj/.venv and create it again from ~/proj with python3 -m venv .venv"
    else
      pass 1
      ok1=1
    fi;;
  link|notdir)
    fail 1 "~/proj/.venv must be a folder that python3 -m venv made, not a link or a file; remove it and run python3 -m venv .venv in ~/proj";;
  *)
    fail 1 "the folder ~/proj/.venv does not exist; go to ~/proj and run python3 -m venv .venv (the name .venv, inside ~/proj)";;
esac
# item 2: the python inside it works and sits in the environment
if [ "$ok1" != 1 ]; then
  fail 2 "the environment cannot be used yet; fix the first item"
elif [ "$py" != ok ]; then
  fail 2 "~/proj/.venv/bin/python is missing; create the environment again with python3 -m venv .venv"
else
  g=$(printf '%s\n' "$facts" | sed -n 's/^X pr //p' | head -n 1)
  [ -n "$g" ] || g='- 0 '
  r=${g%% *}; g=${g#* }; b=${g#* }
  case $r in T|B|-) ;; ''|*[!0-9]*|????*) r=1;; esac
  got=$(printf '%s' "$b" | base64 -d 2>/dev/null | head -c 16384)
  pre=$(printf '%s\n' "$got" | sed -n 's/^P //p' | head -n 1 | norm)
  case $r in
    T|B) fail 2 "~/proj/.venv/bin/python ran for more than 3 seconds; it should start python, print and stop";;
    *) if [ "$pre" = "$PROJ/.venv" ]; then
         pass 2
       else
         fail 2 "~/proj/.venv/bin/python should report ~/proj/.venv as its prefix and it reported $(safe "${pre:-nothing}"); it must be the python that python3 -m venv put there, not a copy or a script"
       fi;;
  esac
fi
# item 3: a report exists
rb=$(fact 'R')
case $rep in
  ok)
    if [ -n "$rb" ]; then
      pass 3
    else
      fail 3 "~/proj/report.txt is empty; remove it and run report.py again with the python of the environment: .venv/bin/python report.py"
    fi;;
  big) fail 3 "~/proj/report.txt is far too big; report.py writes a few short lines, so remove it and run report.py again";;
  link|notfile|unreadable) fail 3 "~/proj/report.txt must be a regular file that report.py wrote; remove it and run report.py again with the python of the environment";;
  *) fail 3 "the file ~/proj/report.txt does not exist; run report.py from ~/proj with the python of the environment: .venv/bin/python report.py";;
esac
# item 4: it was written by this lab's report.py under the environment's python
key=$(cat /var/lib/lf-lab/04-venv.key 2>/dev/null)
want=$(cat /var/lib/lf-lab/04-venv.sum 2>/dev/null)
have=$(fact 'H')
if [ "$rep" != ok ] || [ -z "$rb" ]; then
  fail 4 "there is no report to read yet; fix the third item"
elif [ -z "$key" ] || [ -z "$want" ]; then
  fail 4 "the check has nothing to compare the report with; restart this task so that its setup runs again"
elif [ "$rpy" != ok ]; then
  fail 4 "~/proj/report.py is missing or is not a plain file; restart this task to get the original report.py back, and do not edit it"
elif [ "$have" != "$want" ]; then
  fail 4 "~/proj/report.py is not the one that the lab gave you (it was changed or replaced); restart this task to get it back, and run it as it is"
else
  rep_txt=$(printf '%s' "$rb" | base64 -d 2>/dev/null)
  pre=$(printf '%s\n' "$rep_txt" | sed -n 's/^prefix=//p' | head -n 1)
  bas=$(printf '%s\n' "$rep_txt" | sed -n 's/^base_prefix=//p' | head -n 1)
  exe=$(printf '%s\n' "$rep_txt" | sed -n 's/^executable=//p' | head -n 1)
  prf=$(printf '%s\n' "$rep_txt" | sed -n 's/^proof=//p' | head -n 1)
  calc=$(printf '%s' "$key:$pre:$exe" | sha256sum | cut -d' ' -f1)
  npre=$(printf '%s' "$pre" | norm)
  nexe=$(printf '%s' "$exe" | norm)
  case $nexe in "$PROJ/.venv/bin/"*) inenv=1;; *) inenv=0;; esac
  if [ -z "$prf" ] || [ "$prf" != "$calc" ]; then
    fail 4 "report.txt was not written by report.py of this lab (it is stale, edited or typed by hand); remove it and run report.py again with the python of the environment: .venv/bin/python report.py"
  elif [ "$npre" != "$PROJ/.venv" ] || [ "$inenv" != 1 ] || [ "$bas" = "$pre" ]; then
    fail 4 "report.txt says that the python that ran report.py had the prefix $(safe "$pre"), not the venv ~/proj/.venv; run it with the python of the environment, not with python3: remove report.txt and run .venv/bin/python report.py"
  else
    pass 4
  fi
fi
exit $rc
