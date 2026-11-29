#!/bin/sh
# Task 05: ~/cause.txt is a non-empty regular file holding exactly the code E1042 (blanks around it are fine).
# The student's file is never printed or interpreted: a fixed reader (run as the student, D45/D52) reports
# its kind, its size and the hex of its first 64 bytes; root only compares those facts.
reader='f=/home/student/cause.txt
if [ -L "$f" ]; then
  echo kind=link
elif [ -f "$f" ]; then
  echo kind=file
  echo "size=$(wc -c < "$f" 2>/dev/null)"
  echo "hex=$(head -c 64 "$f" 2>/dev/null | od -An -v -tx1 | tr -d " \n")"
else
  echo kind=none
fi'
facts=$(su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
kind=$(printf '%s\n' "$facts" | sed -n 's/^kind=//p' | head -n 1)
size=$(printf '%s\n' "$facts" | sed -n 's/^size=//p' | head -n 1 | tr -d ' ')
hex=$(printf '%s\n' "$facts" | sed -n 's/^hex=//p' | head -n 1)
case $size in
  ''|*[!0-9]*) size=0;;
esac
case $hex in
  *[!0-9a-f]*) hex=;;
esac
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1 $2"; rc=1; }
rc=0
if [ "$kind" = "file" ] && [ "$size" -gt 0 ]; then
  pass 1
else
  fail 1 "~/cause.txt is missing, empty, or not a regular file; write the answer into it with a redirect, for example echo ... > ~/cause.txt"
fi
# E1042 in hex is 4531303432; allowed around it: spaces and tabs before, spaces, tabs and CR after, one final newline.
if [ "$kind" = "file" ] && [ "$size" -le 64 ] && printf '%s\n' "$hex" | grep -Eq '^(20|09)*4531303432(20|09|0d)*(0a)?$'; then
  pass 2
else
  fail 2 "~/cause.txt must hold only the code of the first log line whose level is ERROR: one line, one word, nothing else; look at the third column of ~/logs/orders.log, not at any line that merely contains the word"
fi
exit $rc
