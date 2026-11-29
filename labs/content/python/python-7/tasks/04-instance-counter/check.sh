#!/bin/sh
# Task 04-instance-counter: ~/counter.py defines class Visitor with a class attribute count that counts the visitors.
# The student side only prints facts, root decides (D52, D191). The module is imported only as student (never
# as root), by path, with python3 -I -B (no script folder, no user site, no PYTHON* variables, so a leftover
# ~/re.py, ~/counter/ or ~/sitecustomize.py cannot shadow anything, and nothing is written in the home), by a small
# harness: one python3 process for the import and one for each group of calls, each with no stdin, a 3 s limit
# and its stderr thrown away. The harness holds no expected value and no verdict. Everything it needs (repr, type,
# isinstance, the write call, its own inputs) is bound inside one function before the student's file is imported,
# and it reports, for every step, only the type name and the repr of what came back (or E and the exception
# name) as short lines of safe characters on a descriptor with a hard-to-guess (not secret) number. Its stdout is cut at 64 KB
# (head -c) and only counted, the reader is bounded too, and every process the run left behind that still carries its marker (it is in
# its environment; one that dropped it is not caught) is killed, so a background process holding the pipe cannot stall the check.
# After 9 s no new run starts (the manager stops a check at 20 s). Root, outside su, holds the hidden inputs
# (new at every run), the expected values, and compares them.
seed=$(od -An -N4 -tu4 /dev/urandom | tr -d ' \n')
kv=$(( seed % 7 + 3 ))
mv=$(( seed / 7 % 4 + 2 ))
LF_ARGS=$(printf 'run %s\ninst %s\n' "$kv" "$mv")
facts=$(LF_ARGS=$LF_ARGS su student -s /bin/sh -c '/bin/sh -s' <<'READER'
cd /home/student || exit 0
d=$(mktemp -d) || exit 0
trap 'rm -rf "$d"' EXIT
tag=$$-$(date +%s)
cat > "$d/reap.sh" <<'REAP'
#!/bin/sh
# kill every process whose environment carries the marker LF_RUN=$1: what the run of the student's code left behind
for e in /proc/[0-9]*/environ; do
  [ -r "$e" ] || continue
  p=${e#/proc/}
  p=${p%/environ}
  [ "$p" = "$$" ] && continue
  if tr '\0' '\n' 2>/dev/null <"$e" | grep -qx "LF_RUN=$1"; then kill -9 "$p" 2>/dev/null; fi
done
exit 0
REAP
cat > "$d/h.py" <<'PYTHON'
import importlib.util
import os
import sys

_fd = os.dup2(3, 200 + os.urandom(1)[0] % 700)
os.close(3)


def _main(_fd=_fd, _get=os.environ.get, _write=os.write, _exit=os._exit, _repr=repr, _type=type,
          _getattr=getattr, _isinstance=isinstance, _issubclass=issubclass, _vars=vars,
          _Base=BaseException, _VE=ValueError, _AE=AttributeError, _join="".join, _int=int, _str=str,
          _range=range, _frozenset=frozenset, _spec=importlib.util.spec_from_file_location,
          _module=importlib.util.module_from_spec, _modules=sys.modules):
    _safe = _frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 _.,'()[]{}:+-/=<>!#@%*&^~;")
    what = _get("LF_KEY", "")
    args = _get("LF_ARG", "").split()

    def say(text):
        try:
            line = _join(c if c in _safe else "?" for c in text)[:160]
        except _Base:
            line = "?"
        try:
            _write(_fd, (line + "\n").encode("ascii"))
        except _Base:
            pass

    def ename(e):
        try:
            return _type(e).__name__
        except _Base:
            return "?"

    def err(e):
        return "E " + ename(e)

    def fact(v):
        try:
            return "R " + _type(v).__name__ + " " + _repr(v)
        except _Base:
            return "R ?"

    def attr(o, name):
        try:
            return fact(_getattr(o, name))
        except _Base as e:
            return err(e)

    def call(fn):
        try:
            return fact(fn())
        except _Base as e:
            return err(e)

    try:
        spec = _spec("counter", "/home/student/counter.py")
        mod = _module(spec)
        _modules["counter"] = mod
        spec.loader.exec_module(mod)
    except _Base as e:
        say("IMPORT " + ename(e))
        _exit(0)

    def cls_of(n):
        try:
            c = _getattr(mod, n, None)
        except _Base:
            return None
        return c if _isinstance(c, _type) else None

    def has(o, name):
        try:
            return fact(name in _vars(o))
        except _Base:
            return "R bool False"

    if what == "import":
        say("OK")
        say("C Visitor " + ("1" if cls_of("Visitor") is not None else "0"))
        _exit(0)
    cls = cls_of("Visitor")
    if cls is None:
        say("NOCLASS Visitor")
        _exit(0)
    if what == "start":
        say(attr(cls, "count"))
    elif what == "run":
        for i in _range(_int(args[0])):
            try:
                cls("v" + _str(i))
            except _Base as e:
                say(err(e))
                continue
            say(attr(cls, "count"))
    elif what == "inst":
        made = []
        try:
            for i in _range(_int(args[0])):
                made.append(cls("v" + _str(i)))
        except _Base as e:
            say(err(e))
            _exit(0)
        say(has(cls, "count"))
        for v in made:
            say(has(v, "count"))
            say(attr(v, "count"))
    _exit(0)


_main()
PYTHON
dead=0
t0=$(date +%s)
run() {
  k=$1
  if [ "$dead" = 1 ]; then printf 'X %s TO 0 \n' "$k"; return; fi
  if [ $(( $(date +%s) - t0 )) -ge 9 ]; then printf 'X %s T 0 \n' "$k"; return; fi
  : >"$d/r"
  rm -f "$d/rc"
  a=$(printf '%s\n' "$LF_ARGS" | sed -n "s/^$k //p" | head -n 1)
  # the exit code is written by the inner sh, so a real timeout (no file) is told from sys.exit(124)
  LF_KEY=$k LF_ARG=$a LF_TG=$tag timeout -k 1 3 sh -c 'ulimit -v 98304 2>/dev/null; LF_RUN=$LF_TG python3 -I -B "$0" </dev/null 2>/dev/null 3>"$1"; echo $? >"$2"; sh "$3" "$LF_TG"' "$d/h.py" "$d/r" "$d/rc" "$d/reap.sh" </dev/null | timeout -k 1 4 stdbuf -o0 head -c 65536 >"$d/o"
  sh "$d/reap.sh" "$tag" </dev/null
  rc=$(cat "$d/rc" 2>/dev/null)
  [ -n "$rc" ] || rc=TO
  [ "$rc" = TO ] && [ "$k" = import ] && dead=1
  printf 'X %s %s %s %s\n' "$k" "$rc" "$(wc -c <"$d/o")" "$(head -c 4000 "$d/r" | tr '\n\000' '|?')"
}
if [ -f /home/student/counter.py ]; then echo "S ok"; else echo "S missing"; fi
if [ -f /home/student/counter.py ]; then
  run import
  run start
  run run
  run inst
fi
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# x KEY: r = exit code (- when there is no fact, TO for a real timeout, T when it was not run), sz = bytes
# printed, o = what the harness said, lines joined with |
x() {
  g=$(printf '%s\n' "$facts" | sed -n "s/^X $1 //p" | head -n 1)
  r=${g%% *}; g=${g#* }; sz=${g%% *}; o=${g#* }
  [ -n "$r" ] || { r=-; sz=0; o=; }
  o=${o%|}
}
# safe: student-derived words as one short printable line
safe() { printf '%s' "$1" | tr -c '[:print:]' '?' | cut -c1-90; }
# show FACT: one fact line of the harness, in words for a hint
show() {
  s=$1
  pre=
  case $s in
    'ok '*) pre='no error, '; s=${s#ok } ;;
    'V '*) pre='a ValueError, '; s=${s#V } ;;
  esac
  case $s in
    'R '*) t=${s#R }; u=; [ -z "$pre" ] || u=$unit; printf '%s%s%s' "$pre" "$u" "$(safe "${t#* }")" ;;
    'E '*) printf '%san error (%s)' "$pre" "$(safe "${s#E }")" ;;
    RO) printf 'an AttributeError (read-only)' ;;
    W) printf 'no error, the value was changed' ;;
    *) printf '%s%s' "$pre" "$(safe "$s")" ;;
  esac
}
# judge N KEY DESC TIP: the harness' answers of run KEY against the expected lines in $want ("label::fact")
judge() {
  n=$1; k=$2; desc=$3; tip=$4
  x "$k"
  if [ "$sz" -ge 65536 ]; then fail "$n" "$desc printed far too much text; it should print nothing at all"; return; fi
  case $r in
    T) fail "$n" "the check ran out of time before it could test $desc: make the file import faster and keep the earlier items quick"; return ;;
    TO) fail "$n" "$desc ran for more than 3 seconds; it should return an answer quickly and not loop forever or wait for input"; return ;;
  esac
  case $o in
    NOCLASS*) fail "$n" "the file ~/counter.py has no class named $(safe "${o#NOCLASS }"); define it with class and that name"; return ;;
    IMPORT*) fail "$n" "$desc did not run: Python could not import ~/counter.py this time ($(safe "${o#IMPORT }"))"; return ;;
  esac
  set -f
  IFS='|'; set -- $o; unset IFS
  bad=
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    label=${line%%::*}; w=${line#*::}
    got=${1-}; [ $# -eq 0 ] || shift
    [ "$got" = "$w" ] && continue
    if [ -z "$got" ]; then
      bad="$label did not give an answer; the program stopped before it, so do not exit the program in the file or in a method"
    else
      bad="$label should give $(show "$w"), it gave $(show "$got")"
    fi
    break
  done <<WANT
$want
WANT
  set +f
  if [ -n "$bad" ]; then
    # the whole hint line stays within 300 characters (the manager cuts there): cut the student-derived part
    m=$((296 - ${#tip})); [ "$m" -ge 40 ] || m=40
    bad=$(printf '%s' "$bad" | cut -c1-"$m")
    fail "$n" "$bad${tip:+; $tip}"
  else pass "$n"; fi
}
unit=
st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
if [ "$st" != ok ]; then
  fail 1 "the file ~/counter.py does not exist; create it with nano ~/counter.py"
  for i in 2 3; do fail $i "~/counter.py cannot be imported yet; fix the first item"; done
  exit 1
fi
x import
if [ "$sz" -ge 65536 ]; then
  fail 1 "importing ~/counter.py printed far too much text; keep loops and print calls out of the top level of the file"
  for i in 2 3; do fail $i "~/counter.py cannot be imported yet; fix the first item"; done
  exit 1
fi
if [ "$r" = TO ]; then
  fail 1 "importing ~/counter.py ran for more than 3 seconds; keep loops, input() and sleeps out of the top level of the file"
  for i in 2 3; do fail $i "~/counter.py cannot be imported yet; fix the first item"; done
  exit 1
fi
case $o in
  OK*) ;;
  IMPORT*)
    fail 1 "Python cannot import ~/counter.py ($(safe "${o#IMPORT }")); run cd ~ && python3 -c 'import counter' yourself and read the error"
    for i in 2 3; do fail $i "~/counter.py cannot be imported yet; fix the first item"; done
    exit 1 ;;
  *)
    fail 1 "importing ~/counter.py did not finish normally; keep exit calls and endless loops out of the top level of the file"
    for i in 2 3; do fail $i "~/counter.py cannot be imported yet; fix the first item"; done
    exit 1 ;;
esac
miss=
for c in Visitor; do
  case "|$o|" in
    *"|C $c 1|"*) ;;
    *) miss=$c; break ;;
  esac
done
if [ -n "$miss" ]; then
  fail 1 "the file ~/counter.py has no class named $miss; define it with class $miss:"
else
  want='Visitor.count before any visitor was made::R int 0'
  judge 1 start "Visitor.count" "give the class a class attribute: write count = 0 in the class body, outside any method (visitors created at the top level of counter.py also count, so keep only the class there)"
fi
want=$(i=1; while [ "$i" -le "$kv" ]; do printf 'Visitor.count after creating visitor %s::R int %s\n' "$i" "$i"; i=$((i + 1)); done)
judge 2 run "Visitor.count" "every Visitor(name) must add one to Visitor.count, so write Visitor.count += 1 in __init__"
want=$(printf 'the count lives in the class Visitor::R bool True\n'; i=1; while [ "$i" -le "$mv" ]; do printf 'visitor %s: count stored in the instance itself::R bool False\nvisitor %s: v.count::R int %s\n' "$i" "$i" "$mv"; i=$((i + 1)); done)
judge 3 inst "the count of the visitors" "count belongs to the class, so change it as Visitor.count (not self.count) and every visitor reads the same number"
exit $rc
