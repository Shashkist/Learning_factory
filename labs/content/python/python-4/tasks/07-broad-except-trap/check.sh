#!/bin/sh
# Task 07-broad-except-trap: ~/stats.py, average(values) and the script around it. The starter hides a
# misspelled name behind `except Exception:`; the fixed file must give the mean, say `no numbers` for
# an empty list and let real errors through.
# The student's code runs only as student (never as root), through python3 -s -B, in a scratch folder
# that is also its HOME and that the check removes (the student's home is never touched), with no
# stdin. average is imported by path (importlib) by a small driver that reads its test calls from
# stdin (lists that are in no task text, and objects that raise a chosen error when they are used),
# closes stdin, stdout and stderr before it imports the student's file (what the file prints goes
# nowhere) and sends facts on a separate descriptor: the type and repr of what a call returned, or the
# error. The script itself is run on arguments that are in no task text. Every run has a 3 s limit,
# its output and its stderr are capped inside the producing pipeline (head -c) and each reader is
# bounded too; one shared time budget covers all runs (the first run that hangs ends the runs, after
# 7 s no new run starts; the manager stops a check at 20 s). The student side prints facts, root
# decides, and the student's text only reaches the hints through printf '%s' with non-printable
# characters replaced (D52, D191).
set -f
facts=$(timeout -k 1 14 su student -s /bin/sh -c '/bin/sh -s' <<'READER'
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
HOME=$d; export HOME
PYTHONDONTWRITEBYTECODE=1; export PYTHONDONTWRITEBYTECODE
unset PYTHONPATH PYTHONSTARTUP PYTHONHOME PYTHONUSERBASE
cd "$d" || exit 0
S=/home/student/stats.py
dead=0
t0=$(date +%s)
DRV='import base64, builtins, errno, importlib.util, json, os, resource, signal, sys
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
class Probe:
    def __init__(self, exc):
        self.exc = exc
    def __iter__(self):
        raise self.exc("probe")
    def __getitem__(self, i):
        raise self.exc("probe")
    def __len__(self):
        return 3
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
    args = [Probe(getattr(builtins, a["raise"])) if isinstance(a, dict) else a for a in json.loads(js)]
    try:
        r = fn(*args)
        say("V", key, enc(type(r).__name__), enc(repr(r)))
    except BaseException as e:
        say("E", key, enc(type(e).__name__), "1" if isinstance(e, ValueError) else "0", enc(e))
os._exit(0)'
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
  runm m "$S" average 'a1 [[3,9,12]]
a2 [[1,2]]
a3 [[10]]
a4 [[-3,3]]
a5 [[0.5,1.5]]
a6 [[1,2,4,5]]
e0 [[]]
b1 [["a","b"]]
b2 [[1,"x"]]
b3 [["7"]]
b4 [{"raise":"NameError"}]
b5 [{"raise":"ValueError"}]
b6 [{"raise":"KeyError"}]
b7 [{"raise":"AttributeError"}]'
  run s1 "$S" 3 9 12
  run s2 "$S" 1 2
  run s3 "$S" 7
  run s4 "$S" -4 4
  run s5 "$S"
  run s6 "$S" 0.5 1.5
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
  case $n in ''|*[!0-9]*) n=1;; esac
  got=$(printf '%s' "$b" | base64 -d 2>/dev/null | head -c 16384 | sed 's/[[:space:]]*$//')
}
shown() {
  if [ "$(printf '%s' "$got" | wc -c)" -gt 200 ]; then printf '%s' "a very long text"; return; fi
  w=$(printf '%s' "$got" | tr '\n' '/' | tr -c '[:print:]' '?' | sed 's/\(.\)\1\{9,\}/\1\1\1.../g' | cut -c1-40)
  [ -n "$w" ] || w=nothing
  printf '%s' "$w"
}
dec() { printf '%s' "$1" | base64 -d 2>/dev/null | head -c 300 | tr '\n' '/' | tr -c '[:print:]' '?' | sed 's/\(.\)\1\{9,\}/\1\1\1.../g' | cut -c1-60; }
# judge KEY WHAT WANT [c]: sets bad (empty when the run is fine); c also wants a clean exit and no stderr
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
  if [ "$4" = c ]; then
    if [ "$r" != 0 ]; then bad="$2 printed the right answer but stopped with an error (exit code $r)"
    elif [ "$n" != 0 ]; then bad="$2 printed the right answer but also wrote to stderr; a normal run prints only its answer, with no traceback"; fi
  fi
}
# call KEY: what the driver saw for a call: kind V (returned) or E (raised) or -, ct type, cv repr or message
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
  link) h="~/stats.py is a link; it must be a regular file with your code in it";;
  notfile) h="~/stats.py is not a regular file; it must be a file with your code in it";;
  unreadable) h="~/stats.py cannot be read; check the permissions with ls -l ~/stats.py";;
  big) h="~/stats.py is far too big for this task (over 64 KiB); it is a few lines";;
  *) h="the file ~/stats.py does not exist; run the setup of this task again to get the starter file";;
esac
use="~/stats.py cannot be used yet; fix the first item"
if [ "$st" != ok ]; then
  fail 1 "$h"
  fail 2 "$use"
  fail 3 "$use"
  fail 4 "$use"
  fail 5 "$use"
  exit 1
fi
x m
imp=$(printf '%s\n' "$got" | sed -n 's/^I //p' | head -n 1)
fnc=$(printf '%s\n' "$got" | sed -n 's/^F //p' | head -n 1)
usable=0
if [ "$r" = T ] || [ "$r" = B ]; then
  fail 1 "~/stats.py ran for more than 3 seconds when it was imported; it should only define the function and stop, not wait for input or loop forever"
elif [ -z "$imp" ]; then
  fail 1 "the check got no answer from ~/stats.py: run python3 -c 'import stats' in your home folder and read the error"
elif [ "$(dec "$imp")" = TooMuchOutput ]; then
  fail 1 "~/stats.py printed far too much text when it was imported; a module should only define its function, and print nothing or very little"
elif [ "$imp" != ok ]; then
  fail 1 "~/stats.py could not be imported ($(dec "$imp")): run python3 -c 'import stats' in your home folder and read the error"
elif [ "$fnc" != ok ]; then
  fail 1 "~/stats.py does not define a function named average: start with def average(values):"
else
  pass 1
  usable=1
fi
if [ "$usable" = 1 ]; then
  # item 2: the mean of lists of numbers (an int that equals the float is fine)
  bad=
  for trio in a1:'[3, 9, 12]':8.0 a2:'[1, 2]':1.5 a3:'[10]':10.0 a4:'[-3, 3]':0.0 a5:'[0.5, 1.5]':1.0 a6:'[1, 2, 4, 5]':3.0; do
    k=${trio%%:*}; rest=${trio#*:}; lst=${rest%:*}; w=${rest##*:}
    call "$k"
    if [ "$kind" = V ] && { [ "$ct" = float ] || [ "$ct" = int ]; } && { [ "$cv" = "$w" ] || [ "$cv" = "${w%.0}" ]; }; then continue; fi
    case $kind in
      E) bad="average($lst) raised an error ($ct) instead of returning the mean; run it yourself and read the error";;
      V) bad="average($lst) should return $w and it returned $cv";;
      *) bad="the check got no answer for average($lst)";;
    esac
    break
  done
  if [ -n "$bad" ]; then
    fail 2 "$bad" "the mean is the sum divided by the count: sum(values) / len(values)"
  else
    pass 2
  fi
  # item 3: an empty list gives the text no numbers
  call e0
  if [ "$kind" = V ] && [ "$ct" = str ] && [ "$cv" = "'no numbers'" ]; then
    pass 3
  else
    case $kind in
      E) bad="average([]) raised an error ($ct) instead of returning the text";;
      V) bad="average([]) should return the text no numbers and it returned $cv";;
      *) bad="the check got no answer for average([])";;
    esac
    fail 3 "$bad" "for an empty list return the text no numbers (lower case)"
  fi
else
  fail 2 "$use"
  fail 3 "$use"
fi
# item 4: the script
bad=
for quad in s1:'3 9 12':8.0 s2:'1 2':1.5 s3:'7':7.0 s4:'-4 4':0.0 s5::'no numbers' s6:'0.5 1.5':1.0; do
  k=${quad%%:*}; rest=${quad#*:}; a=${rest%%:*}; w=${rest#*:}
  judge "$k" "python3 ~/stats.py $a" "$w" c
  [ -n "$bad" ] && break
done
if [ -n "$bad" ]; then
  fail 4 "$bad" "the script turns its arguments into floats and prints average(...) of them: 3 9 12 gives 8.0, no arguments give no numbers"
else
  pass 4
fi
# item 5: a real mistake must come through as an error
if [ "$usable" = 1 ]; then
  x m
  bad=
  for pair in b1:'["a", "b"]' b2:'[1, "x"]' b3:'["7"]' b4:'an object that raises NameError when it is used' b5:'an object that raises ValueError when it is used' b6:'an object that raises KeyError when it is used' b7:'an object that raises AttributeError when it is used'; do
    k=${pair%%:*}; what=${pair#*:}
    call "$k"
    if [ "$kind" = E ]; then continue; fi
    case $kind in
      V) bad="average($what) did not fail, it returned $cv";;
      *) bad="the check got no answer for average($what)";;
    esac
    break
  done
  if [ -n "$bad" ]; then
    fail 5 "$bad" "a bare except or except Exception swallows real mistakes, such as a misspelled name; catch only ZeroDivisionError, or test for the empty list with an if"
  else
    pass 5
  fi
else
  fail 5 "$use"
fi
exit $rc
