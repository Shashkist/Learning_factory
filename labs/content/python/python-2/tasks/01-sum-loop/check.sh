#!/bin/sh
# Task 01-sum-loop: ~/sum.txt holds the sum of 1 to 100.
# The file is the state. It is read only as student, only if it is a regular file (never a symlink or a
# FIFO), and only if it is shorter than 100 bytes (a longer file fails, the right one is 5 bytes). Student text is shown only when it is a short number, and only
# through printf '%s' (D52, D191).
facts=$(su student -s /bin/sh -c '/bin/sh -s' <<'READER'
f=/home/student/sum.txt
if [ -L "$f" ]; then
  echo "S link"
elif [ -f "$f" ] && [ ! -r "$f" ]; then
  echo "S unreadable"
elif [ -f "$f" ]; then
  echo "S ok"
  echo "Z $(wc -c <"$f" 2>/dev/null)"
  printf 'C %s\n' "$(head -c 100 "$f" 2>/dev/null | tr '\t\r\n\000' '   ?' | sed 's/^ *//; s/ *$//')"
else
  echo "S missing"
fi
READER
)
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }

st=$(printf '%s\n' "$facts" | sed -n 's/^S //p' | head -n 1)
case $st in
  ok) pass 1 ;;
  unreadable)
    fail 1 "~/sum.txt exists but you cannot read it; make it readable with chmod 644 ~/sum.txt (or write it again with > from your script)"
    fail 2 "~/sum.txt cannot be read yet; fix the first item"
    exit 1 ;;
  link)
    fail 1 "~/sum.txt is a link to another file; delete it with rm ~/sum.txt and write a real file"
    fail 2 "~/sum.txt cannot be read yet; fix the first item"
    exit 1 ;;
  *)
    fail 1 "the file ~/sum.txt does not exist (or is not a regular file); create it by sending the output of your script into it with >"
    fail 2 "~/sum.txt cannot be read yet; fix the first item"
    exit 1 ;;
esac

c=$(printf '%s\n' "$facts" | sed -n 's/^C //p' | head -n 1)
size=$(printf '%s\n' "$facts" | sed -n 's/^Z //p' | head -n 1)
if [ "${size:-0}" -ge 100 ]; then
  fail 2 "~/sum.txt is much longer than a number; it should hold only the sum of every whole number from 1 to 100, 100 included, and nothing else"
elif [ "$c" = 5050 ]; then
  pass 2
else
  case $c in
    '') what="~/sum.txt is empty" ;;
    *[!0-9.,-]*) what="~/sum.txt holds more than the sum, and the file should hold only the number" ;;
    *) what="~/sum.txt holds $(printf '%s' "$c" | cut -c1-12)" ;;
  esac
  fail 2 "$what; it should hold the sum of every whole number from 1 to 100, 100 included (add them in a loop, and remember that the stop value of range is not included, so the last number added is one before it)"
fi
exit $rc
