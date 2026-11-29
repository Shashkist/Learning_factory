#!/bin/sh
# Task 03-helpers-main: ~/helpers.py defines greet(name) that returns `Hello, NAME!`; ~/main.py NAME
# imports it and prints what it returns.
# The student's code runs only as student (never as root), through python3 -s -B, in a scratch folder
# that is also its HOME and that the check removes (the student's home is never touched), with no
# stdin. helpers.py is imported by path (importlib) by a small driver that reads its test calls from
# stdin, closes stdin, stdout and stderr before it imports the student's file (what the file prints
# goes nowhere) and sends facts on a separate descriptor: the type and repr of what greet returned, or
# the error. main.py is run on names that are in no task text, and a copy of it runs next to a
# different helpers.py to see that it really imports greet. Every run has a 3 s limit, its output and
# its stderr are capped inside the producing pipeline (head -c) and each reader is bounded too; one
# shared time budget covers all runs (the first run that hangs ends the runs, after 7 s no new run
# starts; the manager stops a check at 20 s). The student side prints facts, root decides, and the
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
H=/home/student/helpers.py
M=/home/student/main.py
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
state() {
  if [ -L "$2" ]; then echo "S $1 link"
  elif [ ! -e "$2" ]; then echo "S $1 missing"
  elif [ ! -f "$2" ]; then echo "S $1 notfile"
  elif [ ! -r "$2" ]; then echo "S $1 unreadable"
  elif [ "$(wc -c <"$2")" -gt 65536 ]; then echo "S $1 big"
  else echo "S $1 ok"
  fi
}
hok=$(state h "$H")
mok=$(state m "$M")
printf '%s\n%s\n' "$hok" "$mok"
if [ "$hok" = "S h ok" ]; then
  runm hm "$H" greet 'g1 ["Noa"]
g2 ["Dana Levi"]
g3 ["x"]
g4 ["Omer-Tal"]'
fi
if [ "$mok" = "S m ok" ]; then
  run m1 "$M" Noa
  run m2 "$M" "Dana Levi"
  run m3 "$M" x
  run m4 "$M" Omer-Tal
  mkdir "$d/p" && cp "$M" "$d/p/main.py" && printf '%s\n' 'def greet(name):' '    return "~~" + name.upper() + "~~"' >"$d/p/helpers.py"
  run pr "$d/p/main.py" Ron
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
# dec B64: a short safe line from a base64 field that the student's code produced
dec() { printf '%s' "$1" | base64 -d 2>/dev/null | head -c 300 | tr '\n' '/' | tr -c '[:print:]' '?' | sed 's/\(.\)\1\{9,\}/\1\1\1.../g' | cut -c1-60; }
# judge KEY WHAT WANT [c]: sets bad (empty when the run is fine); c also wants a clean exit and no stderr
judge() {
  x "$1"; bad=
  case $r in
    T) bad="$2 ran for more than 3 seconds; it should do its job and stop, not wait for input or loop forever"; return;;
    B) bad="the check ran out of time before it could try $2; the code is too slow, each run should take well under a second"; return;;
    -) bad="the check got no answer for $2; fix the earlier items first"; return;;
  esac
  if [ "$b" != "$(printf '%s' "$3" | base64 -w0)" ] && [ "$b" != "$(printf '%s\n' "$3" | base64 -w0)" ]; then
    if [ "$r" != 0 ]; then bad="$2 stopped with exit code $r and printed $(shown); run it yourself to see the error"
    elif [ -z "$got" ]; then bad="$2 printed nothing; did you forget print?"
    elif [ "$got" = "$3" ]; then bad="$2 printed the right text with extra spaces or empty lines; print it once, with nothing else"
    else bad="$2 should print $3, it printed $(shown)"; fi
    return
  fi
  if [ "$4" = c ]; then
    if [ "$r" != 0 ]; then bad="$2 printed the right answer but stopped with an error (exit code $r)"
    elif [ "$n" != 0 ]; then bad="$2 printed the right answer but also wrote to stderr; a normal run prints only its answer, with no traceback"; fi
  fi
}
# sthint FILE STATE: why a file cannot be used
sthint() {
  case $2 in
    link) printf '%s' "$1 is a link; it must be a regular file with your code in it";;
    notfile) printf '%s' "$1 is not a regular file; it must be a file with your code in it";;
    unreadable) printf '%s' "$1 cannot be read; check the permissions with ls -l $1";;
    big) printf '%s' "$1 is far too big for this task (over 64 KiB)";;
    *) printf '%s' "the file $1 does not exist; create it with nano $1";;
  esac
}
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
hs=$(printf '%s\n' "$facts" | sed -n 's/^S h //p' | head -n 1)
ms=$(printf '%s\n' "$facts" | sed -n 's/^S m //p' | head -n 1)
# item 1 and 2: helpers.py
hm=0
if [ "$hs" != ok ]; then
  fail 1 "$(sthint "~/helpers.py" "$hs")"
  fail 2 "~/helpers.py cannot be used yet; fix the first item"
else
  x hm
  imp=$(printf '%s\n' "$got" | sed -n 's/^I //p' | head -n 1)
  fnc=$(printf '%s\n' "$got" | sed -n 's/^F //p' | head -n 1)
  if [ "$r" = T ] || [ "$r" = B ]; then
    fail 1 "~/helpers.py ran for more than 3 seconds when it was imported; it should only define the function and stop, not wait for input or loop forever"
    fail 2 "~/helpers.py cannot be used yet; fix the first item"
  elif [ -z "$imp" ]; then
    fail 1 "the check got no answer from ~/helpers.py: run python3 -c 'import helpers' in your home folder and read the error"
    fail 2 "~/helpers.py cannot be used yet; fix the first item"
  elif [ "$(dec "$imp")" = TooMuchOutput ]; then
    fail 1 "~/helpers.py printed far too much text when it was imported; a module should only define its function, and print nothing or very little"
    fail 2 "~/helpers.py cannot be used yet; fix the first item"
  elif [ "$imp" != ok ]; then
    fail 1 "~/helpers.py could not be imported ($(dec "$imp")): run python3 -c 'import helpers' in your home folder and read the error"
    fail 2 "~/helpers.py cannot be used yet; fix the first item"
  elif [ "$fnc" != ok ]; then
    fail 1 "~/helpers.py does not define a function named greet: start with def greet(name):"
    fail 2 "~/helpers.py cannot be used yet; fix the first item"
  else
    pass 1
    hm=1
  fi
fi
if [ "$hm" = 1 ]; then
  bad=
  for pair in g1:Noa g2:"Dana Levi" g3:x g4:Omer-Tal; do
    k=${pair%%:*}; nm=${pair#*:}
    call "$k"
    if [ "$kind" = V ] && [ "$ct" = str ] && [ "$cv" = "'Hello, $nm!'" ]; then continue; fi
    case $kind in
      E) bad="greet(\"$nm\") raised an error ($ct) instead of returning the text; run it yourself and read the error";;
      V) if [ "$ct" = NoneType ]; then
           bad="greet(\"$nm\") returned None: the function must return the text with return, not print it"
         else
           bad="greet(\"$nm\") should return the text Hello, $nm! and it returned $cv"
         fi;;
      *) bad="the check got no answer for greet(\"$nm\"); fix the first item";;
    esac
    break
  done
  if [ -n "$bad" ]; then
    fail 2 "$bad" "the text is Hello, then a comma and a space, the name, and an exclamation mark, and it is returned"
  else
    pass 2
  fi
fi
# item 3 and 4: main.py
if [ "$ms" != ok ]; then
  fail 3 "$(sthint "~/main.py" "$ms")"
  fail 4 "~/main.py cannot be used yet; fix the third item"
else
  bad=
  for pair in m1:Noa m2:"Dana Levi" m3:x m4:Omer-Tal; do
    k=${pair%%:*}; nm=${pair#*:}
    judge "$k" "python3 ~/main.py \"$nm\"" "Hello, $nm!" c
    [ -n "$bad" ] && break
  done
  if [ -n "$bad" ]; then
    fail 3 "$bad" "main.py prints exactly what greet returns for the name in sys.argv[1], once, and nothing else"
  else
    pass 3
  fi
  judge pr "python3 main.py next to another helpers.py" "~~RON~~"
  if [ -n "$bad" ]; then
    fail 4 "$bad" "main.py must import greet (from helpers import greet) and print what it returns, not build the text itself"
  else
    pass 4
  fi
fi
exit $rc
