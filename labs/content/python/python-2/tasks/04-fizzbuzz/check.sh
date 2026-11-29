#!/bin/sh
# Task 04-fizzbuzz: ~/fizz.txt holds FizzBuzz for 1 to 30, one entry per line.
# The file is the state. It is read only as student, only if it is a regular file (never a symlink or a
# FIFO), and only its first 1000 bytes (the right file is about 120). The student side only passes the
# lines on, each one behind the prefix "L ", and root compares them with what FizzBuzz prints (D52, D191).
# Student text is shown only for a plain line and only through printf '%s'.
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
f=/home/student/fizz.txt
if [ -L "$f" ]; then
  echo "S link"
elif [ -f "$f" ]; then
  echo "S ok"
  echo "Z $(wc -c <"$f" 2>/dev/null)"
  head -c 1000 "$f" 2>/dev/null | tr '\000' '?' | sed 's/^/L /'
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
# want N: what FizzBuzz prints for N, in w
want() {
  if [ $(( $1 % 15 )) = 0 ]; then w=FizzBuzz
  elif [ $(( $1 % 3 )) = 0 ]; then w=Fizz
  elif [ $(( $1 % 5 )) = 0 ]; then w=Buzz
  else w=$1
  fi
}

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
lines=$(printf '%s\n' "$facts" | grep -c '^L ')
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

# compare line by line (the END after the lines keeps $(...) from dropping a last empty line): b = the first wrong plain line, f = the first wrong line that must be FizzBuzz
n=0; bn=; bg=; fn=; fg=
while IFS= read -r line; do
  n=$((n + 1))
  [ "$n" -le 30 ] || break
  want "$n"
  [ "$line" = "$w" ] && continue
  if [ $(( n % 15 )) = 0 ]; then
    [ -n "$fn" ] || { fn=$n; fg=$line; }
  else
    [ -n "$bn" ] || { bn=$n; bg=$line; }
  fi
done <<LINES
$(printf '%s\n' "$facts" | sed -n 's/^L //p'; echo END)
LINES

# a wrong line is shown by its letters and digits only, and a hidden character is named when only it is wrong
if [ -n "$bn" ]; then
  want "$bn"
  if [ "$(plain "$bg")" = "$w" ]; then
    fail 2 "line $bn has the right word ($w) but also extra spaces or a hidden character (a Windows line end, for example); the line should hold exactly $w and nothing else"
  else
    fail 2 "line $bn should be what FizzBuzz prints for $bn (Fizz for a multiple of 3, Buzz for a multiple of 5, otherwise the number) and it holds '$(plain "$bg")'; check the spelling too, capital F and capital B"
  fi
else
  pass 2
fi
if [ -n "$fn" ]; then
  if [ "$(plain "$fg")" = FizzBuzz ]; then
    fail 3 "line $fn has the right word (FizzBuzz) but also extra spaces or a hidden character (a Windows line end, for example); the line should hold exactly FizzBuzz and nothing else"
  else
    fail 3 "line $fn is a multiple of both 3 and 5, so it should be FizzBuzz, and it holds '$(plain "$fg")'; test for both (i % 15 == 0) before you test for 3 or for 5"
  fi
else
  pass 3
fi
exit $rc
