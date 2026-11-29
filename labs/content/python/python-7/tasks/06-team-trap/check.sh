#!/bin/sh
# Task 06-team-trap: ~/team.py defines class Team with add and a members list.
# The student side only prints facts, root decides (D52, D191). The module is imported only as student (never
# as root), by path, with python3 -I -B (no script folder, no user site, no PYTHON* variables, so a leftover
# ~/re.py, ~/team/ or ~/sitecustomize.py cannot shadow anything, and nothing is written in the home), by a small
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
gen=$(awk -v seed="$seed" '
function r(a, b) { return a + int(rand() * (b - a + 1)) }
function lst(s, from, to,    n, i, out) {
  n = split(s, P, " ")
  out = ""
  for (i = from; i <= to; i++) out = out (i > from ? ", " : "") q P[i] q
  return "[" out "]"
}
BEGIN {
  srand(seed % 1000003)
  q = "\047"
  split("tal yoni riv omer", HI, " ")
  split("amir dana lior noa", LO, " ")
  split("tal yoni riv omer amir dana lior noa", ALL, " ")
  a = HI[r(1, 4)]
  b = LO[r(1, 4)]
  do { c = ALL[r(1, 8)] } while (c == a)
  seq = a " " b " " a " " c
  n = r(2, 3)
  for (i = 1; i <= n; i++) seq = seq " " ALL[r(1, 8)]
  own = ""
  for (i = 1; i <= 5; i++) own = own (i > 1 ? " " : "") ALL[r(1, 8)]
  print "OA " own
  printf "OW a new Team made after another one was filled::R list []\n"
  printf "OW the members of the first team::R list %s\n", lst(own, 1, 3)
  printf "OW the members of the second team after one add::R list %s\n", lst(own, 4, 4)
  printf "OW the second team after the first team list was changed::R list %s\n", lst(own, 4, 4)
  print "AA " seq
  printf "AW the members after adding %s::R list %s\n", seq, lst(seq, 1, split(seq, Z, " "))
}')
oa=$(printf '%s\n' "$gen" | sed -n 's/^OA //p')
ow=$(printf '%s\n' "$gen" | sed -n 's/^OW //p')
aa=$(printf '%s\n' "$gen" | sed -n 's/^AA //p')
aw=$(printf '%s\n' "$gen" | sed -n 's/^AW //p')
LF_ARGS=$(printf 'own %s\nadd %s\n' "$oa" "$aa")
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
        spec = _spec("team", "/home/student/team.py")
        mod = _module(spec)
        _modules["team"] = mod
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
        say("C Team " + ("1" if cls_of("Team") is not None else "0"))
        _exit(0)
    cls = cls_of("Team")
    if cls is None:
        say("NOCLASS Team")
        _exit(0)
    if what == "own":
        try:
            t1 = cls()
            t1.add(args[0])
            t1.add(args[1])
            t1.add(args[2])
            t2 = cls()
            say(attr(t2, "members"))
            t2.add(args[3])
            say(attr(t1, "members"))
            say(attr(t2, "members"))
            t1.members.append(args[4])
            say(attr(t2, "members"))
        except _Base as e:
            say(err(e))
    elif what == "add":
        try:
            t = cls()
            for n in args:
                t.add(n)
        except _Base as e:
            say(err(e))
            _exit(0)
        say(attr(t, "members"))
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
if [ -f /home/student/team.py ]; then echo "S ok"; else echo "S missing"; fi
if [ -f /home/student/team.py ]; then
  run import
  run own
  run add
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
    NOCLASS*) fail "$n" "the file ~/team.py has no class named $(safe "${o#NOCLASS }"); define it with class and that name"; return ;;
    IMPORT*) fail "$n" "$desc did not run: Python could not import ~/team.py this time ($(safe "${o#IMPORT }"))"; return ;;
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
  fail 1 "the file ~/team.py does not exist; create it with nano ~/team.py"
  for i in 2 3; do fail $i "~/team.py cannot be imported yet; fix the first item"; done
  exit 1
fi
x import
if [ "$sz" -ge 65536 ]; then
  fail 1 "importing ~/team.py printed far too much text; keep loops and print calls out of the top level of the file"
  for i in 2 3; do fail $i "~/team.py cannot be imported yet; fix the first item"; done
  exit 1
fi
if [ "$r" = TO ]; then
  fail 1 "importing ~/team.py ran for more than 3 seconds; keep loops, input() and sleeps out of the top level of the file"
  for i in 2 3; do fail $i "~/team.py cannot be imported yet; fix the first item"; done
  exit 1
fi
case $o in
  OK*) ;;
  IMPORT*)
    fail 1 "Python cannot import ~/team.py ($(safe "${o#IMPORT }")); run cd ~ && python3 -c 'import team' yourself and read the error"
    for i in 2 3; do fail $i "~/team.py cannot be imported yet; fix the first item"; done
    exit 1 ;;
  *)
    fail 1 "importing ~/team.py did not finish normally; keep exit calls and endless loops out of the top level of the file"
    for i in 2 3; do fail $i "~/team.py cannot be imported yet; fix the first item"; done
    exit 1 ;;
esac
miss=
for c in Team; do
  case "|$o|" in
    *"|C $c 1|"*) ;;
    *) miss=$c; break ;;
  esac
done
if [ -n "$miss" ]; then
  fail 1 "the file ~/team.py has no class named $miss; define it with class $miss:"
else
  pass 1
fi
want=$ow
judge 2 own "the members of two teams" "every Team needs its own members list: a list written once at class level (or as a default value) is shared by all the teams, so create it in __init__ for each team"
want=$aw
judge 3 add "add" "add(member) appends the name to the end of members, in order, and keeps repeated names; members is a list"
exit $rc
