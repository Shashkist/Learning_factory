#!/bin/sh
# Task 05-negative-age: ~/age.py defines check_age(age): ValueError("age cannot be negative") for a
# negative age, the age itself otherwise.
# The student's module is imported only as student (never as root), through python3 -s -B, in a
# scratch folder that is also its HOME and that the check removes (the student's home is never
# touched), by a small driver that imports the file by path (importlib), reads its test calls from
# stdin (ages that are in no task text), closes stdin, stdout and stderr before it imports the
# student's file (what the file prints goes nowhere) and sends facts on a separate descriptor: the
# type and repr of what the call returned, or the error with its type, a ValueError flag and its
# message. Root compares. The run has a 3 s limit, its output is capped inside the producing
# pipeline (head -c) and the reader is bounded too; the manager stops a check at 20 s. The student's
# text only reaches the hints through printf '%s' with non-printable characters replaced (D52, D191).
set -f
facts=$(timeout -k 1 14 su student -s /bin/sh -c '/bin/sh -s' <<'READER'
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
HOME=$d; export HOME
PYTHONDONTWRITEBYTECODE=1; export PYTHONDONTWRITEBYTECODE
unset PYTHONPATH PYTHONSTARTUP PYTHONHOME PYTHONUSERBASE
cd "$d" || exit 0
S=/home/student/age.py
dead=0
t0=$(date +%s)
DRV='import base64, errno, importlib.util, json, os, resource, signal, sys
out = os.fdopen(os.dup(1), "w")
raw = sys.stdin.read()
path = sys.argv[1]
name = sys.argv[2]
nul = os.open(os.devnull, os.O_RDWR)
sink = os.open("student-output.tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.dup2(nul, 0)
os.dup2(sink, 1)
os.dup2(sink, 2)
resource.setrlimit(resource.RLIMIT_FSIZE, (65536, 65536))
signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
sys.argv[:] = ["script.py"]
b64 = base64.b64encode
def enc(v):
    return b64(str(v)[:300].encode("utf-8", "replace")).decode()
def say(*p):
    out.write(" ".join(p) + "\n")
    out.flush()
try:
    spec = importlib.util.spec_from_file_location("student_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
except BaseException as e:
    say("I", enc("TooMuchOutput" if isinstance(e, OSError) and e.errno == errno.EFBIG else type(e).__name__))
    os._exit(0)
say("I", "ok")
fn = getattr(mod, name, None)
if not callable(fn):
    say("F", "none")
    os._exit(0)
say("F", "ok")
for line in raw.splitlines():
    key, _, js = line.partition(" ")
    args = json.loads(js)
    try:
        r = fn(*args)
        say("V", key, enc(type(r).__name__), enc(repr(r)))
    except BaseException as e:
        say("E", key, enc(type(e).__name__), "1" if isinstance(e, ValueError) else "0", enc(e))
os._exit(0)'
runm() {
  k=$1
  if [ "$dead" = 1 ]; then printf 'X %s T 0 \n' "$k"; return; fi
  if [ $(( $(date +%s) - t0 )) -ge 7 ]; then printf 'X %s B 0 \n' "$k"; return; fi
  rm -f "$d/o" "$d/rc" "$d/student-output.tmp"
  { printf '%s\n' "$4" | timeout -k 1 3 sh -c 'ulimit -v 98304 2>/dev/null; exec python3 -s -B "$@"' sh -c "$DRV" "$2" "$3" 2>/dev/null; timeout -k 1 1 sh -c 'echo "$1" >"$2"' sh "$?" "$d/rc"; } | timeout -k 1 5 sh -c 'exec stdbuf -o0 head -c 16384 >"$1"' sh "$d/o"
  if [ ! -f "$d/o" ] || [ ! -f "$d/rc" ]; then rm -f "$d/o" "$d/rc"; printf 'X %s 1 0 \n' "$k"; return; fi
  rc=$(timeout -k 1 1 head -c 8 "$d/rc" 2>/dev/null)
  case $rc in 124|137) dead=1; rc=T;; esac
  case $rc in T) ;; ''|*[!0-9]*|????*) rc=1;; esac
  printf 'X %s %s 0 %s\n' "$k" "${rc:-1}" "$(timeout -k 1 1 base64 -w0 "$d/o" 2>/dev/null)"
}
if [ -L "$S" ]; then echo "S link"
elif [ ! -e "$S" ]; then echo "S missing"
elif [ ! -f "$S" ]; then echo "S notfile"
elif [ ! -r "$S" ]; then echo "S unreadable"
elif [ "$(wc -c <"$S")" -gt 65536 ]; then echo "S big"
else echo "S ok"
fi
if [ -f "$S" ] && [ ! -L "$S" ] && [ -r "$S" ] && [ "$(wc -c <"$S")" -le 65536 ]; then
  runm m "$S" check_age 'n1 [-5]
n2 [-42]
n3 [-1000]
n4 [-3]
p1 [0]
p2 [7]
p3 [18]
p4 [143]
p5 [1]'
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
x() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  [ -n "$g" ] || g='- 0 '
  r=${g%% *}; g=${g#* }; n=${g%% *}; b=${g#* }
  case $r in T|B|-) ;; ''|*[!0-9]*|????*) r=1;; esac
  got=$(printf '%s' "$b" | base64 -d 2>/dev/null | head -c 16384 | sed 's/[[:space:]]*$//')
}
dec() { printf '%s' "$1" | base64 -d 2>/dev/null | head -c 300 | tr '\n' '/' | tr -c '[:print:]' '?' | sed 's/\(.\)\1\{9,\}/\1\1\1.../g' | cut -c1-60; }
# call KEY: what the driver saw for a call: kind V (returned) or E (raised) or -, ct type, cv repr or message, cf 1 for ValueError
call() {
  l=$(printf '%s\n' "$got" | grep -E "^[VE] $1 " | head -n 1)
  kind=${l%% *}; [ -n "$l" ] || kind=-
  ct=; cv=; cf=
  set -- $l
  case $kind in
    V) ct=$(dec "$3"); cv=$(dec "$4");;
    E) ct=$(dec "$3"); cf=$4; cv=$(dec "$5");;
  esac
}
st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
case $st in
  ok) ;;
  link) h="~/age.py is a link; it must be a regular file with your code in it";;
  notfile) h="~/age.py is not a regular file; it must be a file with your code in it";;
  unreadable) h="~/age.py cannot be read; check the permissions with ls -l ~/age.py";;
  big) h="~/age.py is far too big for this task (over 64 KiB); the function is a few lines";;
  *) h="the file ~/age.py does not exist; create it with nano ~/age.py";;
esac
use="~/age.py cannot be used yet; fix the first item"
if [ "$st" != ok ]; then
  fail 1 "$h"
  fail 2 "$use"
  fail 3 "$use"
  fail 4 "$use"
  exit 1
fi
x m
imp=$(printf '%s\n' "$got" | sed -n 's/^I //p' | head -n 1)
fnc=$(printf '%s\n' "$got" | sed -n 's/^F //p' | head -n 1)
if [ "$r" = T ] || [ "$r" = B ]; then
  fail 1 "~/age.py ran for more than 3 seconds when it was imported; it should only define the function and stop, not wait for input or loop forever"
elif [ -z "$imp" ]; then
  fail 1 "the check got no answer from ~/age.py: run python3 -c 'import age' in your home folder and read the error"
elif [ "$(dec "$imp")" = TooMuchOutput ]; then
  fail 1 "~/age.py printed far too much text when it was imported; a module should only define its function, and print nothing or very little"
elif [ "$imp" != ok ]; then
  fail 1 "~/age.py could not be imported ($(dec "$imp")): run python3 -c 'import age' in your home folder and read the error"
elif [ "$fnc" != ok ]; then
  fail 1 "~/age.py does not define a function named check_age: start with def check_age(age):"
else
  pass 1
  # item 2: ages that are not negative come back unchanged
  bad=
  for pair in p1:0 p2:7 p3:18 p4:143 p5:1; do
    k=${pair%%:*}; v=${pair#*:}
    call "$k"
    if [ "$kind" = V ] && [ "$ct" = int ] && [ "$cv" = "$v" ]; then continue; fi
    case $kind in
      E) bad="check_age($v) raised an error ($ct) but $v is a valid age";;
      V) bad="check_age($v) should return $v and it returned $cv";;
      *) bad="the check got no answer for check_age($v)";;
    esac
    break
  done
  if [ -n "$bad" ]; then
    fail 2 "$bad" "for every age that is not negative, 0 included, return the age itself, unchanged and as a number"
  else
    pass 2
  fi
  # item 3: a negative age raises ValueError
  bad=
  for pair in n1:-5 n2:-42 n3:-1000 n4:-3; do
    k=${pair%%:*}; v=${pair#*:}
    call "$k"
    if [ "$kind" = E ] && [ "$cf" = 1 ]; then continue; fi
    case $kind in
      E) bad="check_age($v) raised $ct, which is not a ValueError";;
      V) bad="check_age($v) did not raise an error, it returned $cv";;
      *) bad="the check got no answer for check_age($v)";;
    esac
    break
  done
  if [ -n "$bad" ]; then
    fail 3 "$bad" "every negative age, not only the one in the task text, must stop with raise ValueError(...)"
  else
    pass 3
  fi
  # item 4: the message is exactly the wanted text
  bad=
  for pair in n1:-5 n2:-42 n3:-1000 n4:-3; do
    k=${pair%%:*}; v=${pair#*:}
    call "$k"
    if [ "$kind" = E ] && [ "$cv" = "age cannot be negative" ]; then continue; fi
    case $kind in
      E) bad="the message of the error for check_age($v) is \"$cv\"";;
      V) bad="check_age($v) did not raise an error, so there is no message";;
      *) bad="the check got no answer for check_age($v)";;
    esac
    break
  done
  if [ -n "$bad" ]; then
    fail 4 "$bad" "it must be exactly age cannot be negative (lower case, no age in it, no full stop): raise ValueError(\"age cannot be negative\")"
  else
    pass 4
  fi
fi
if [ "$imp" != ok ] || [ "$fnc" != ok ] || [ "$r" = T ] || [ "$r" = B ]; then
  fail 2 "$use"
  fail 3 "$use"
  fail 4 "$use"
fi
exit $rc
