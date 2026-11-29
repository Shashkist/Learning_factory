#!/bin/sh
# Task 04-fizzbuzz: ~/fizz.txt holds FizzBuzz for 1 to 30, one entry per line.
# The file is the state. It is read only as student, only if it is a regular file (never a symlink or a
# FIFO), and only its first 1000 bytes (the right file is about 120). The student side prints facts and
# root decides. Student text is shown only for a plain line and only through printf '%s' (D52, D191).
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
f=/home/student/fizz.txt
if [ -L "$f" ]; then
  echo "S link"
elif [ -f "$f" ]; then
  echo "S ok"
  echo "Z $(wc -c <"$f" 2>/dev/null)"
  head -c 1000 "$f" 2>/dev/null | awk '
    function want(i) { return i % 15 == 0 ? "FizzBuzz" : i % 3 == 0 ? "Fizz" : i % 5 == 0 ? "Buzz" : i "" }
    { if (NR <= 30 && $0 != want(NR)) {
        if (NR % 15 == 0) { if (!f) { f = NR; fg = $0 } }
        else if (!b) { b = NR; bg = $0 } } }
    END { print "L " NR; if (b) print "B " b " " bg; if (f) print "F " f " " fg }'
else
  echo "S missing"
fi
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# plain: student text as one short safe line, only letters and digits survive
plain() { printf '%s' "$1" | tr -cd 'A-Za-z0-9' | cut -c1-12; }

st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
case $st in
  ok) ;;
  link)
    fail 1 "~/fizz.txt is a link to another file; delete it with rm ~/fizz.txt and write a real file"
    fail 2 "~/fizz.txt cannot be read yet; fix the first item"
    fail 3 "~/fizz.txt cannot be read yet; fix the first item"
    exit 1 ;;
  *)
    fail 1 "the file ~/fizz.txt does not exist (or is not a regular file); create it by sending the output of your script into it with >"
    fail 2 "~/fizz.txt cannot be read yet; fix the first item"
    fail 3 "~/fizz.txt cannot be read yet; fix the first item"
    exit 1 ;;
esac

size=$(printf '%s\n' "$facts" | sed -n 's/^Z //p' | head -n 1)
lines=$(printf '%s\n' "$facts" | sed -n 's/^L //p' | head -n 1)
if [ "$lines" != 30 ] || [ "${size:-0}" -ge 1000 ]; then
  if [ "${size:-0}" -ge 1000 ]; then
    fail 1 "~/fizz.txt is much longer than 30 FizzBuzz lines; it should hold exactly 30 lines, one entry per line"
  else
    fail 1 "~/fizz.txt has ${lines:-0} lines and it should have exactly 30, one entry per line (for 1 to 30: range(1, 31), because the stop value of range is not included)"
  fi
  fail 2 "the lines of ~/fizz.txt cannot be compared yet; fix the first item"
  fail 3 "the lines of ~/fizz.txt cannot be compared yet; fix the first item"
  exit 1
fi
pass 1

b=$(printf '%s\n' "$facts" | sed -n 's/^B //p' | head -n 1)
if [ -n "$b" ]; then
  fail 2 "line ${b%% *} should be what FizzBuzz prints for ${b%% *} (Fizz for a multiple of 3, Buzz for a multiple of 5, otherwise the number) and it holds '$(plain "${b#* }")'; check the spelling too, capital F and capital B"
else
  pass 2
fi
f=$(printf '%s\n' "$facts" | sed -n 's/^F //p' | head -n 1)
if [ -n "$f" ]; then
  fail 3 "line ${f%% *} is a multiple of both 3 and 5, so it should be FizzBuzz, and it holds '$(plain "${f#* }")'; test for both (i % 15 == 0) before you test for 3 or for 5"
else
  pass 3
fi
exit $rc
