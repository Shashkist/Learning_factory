#!/bin/sh
# Task 03: ~/nc-8081.txt says open or closed, and the word follows the live state of port 8081:
# nc asks the port again every time this check runs. Student text is never printed.
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# the value of an answer file (a regular file, at most 64 KiB): set only when the file holds exactly one non-empty line with one word
answer() {
  su student -s /bin/sh -c "test -f /home/student/$1 && head -c 65536 /home/student/$1" </dev/null 2>/dev/null | awk 'NF { n++; w = NF; v = $1 } END { if (n == 1 && w == 1) print v }'
}
has() { su student -s /bin/sh -c "test -f /home/student/$1 && test -s /home/student/$1" </dev/null 2>/dev/null; }

val=$(answer nc-8081.txt)
if timeout 5 nc -z -w 2 127.0.0.1 8081 </dev/null >/dev/null 2>&1; then now=open; else now=closed; fi

if has nc-8081.txt; then pass 1; else fail 1 "~/nc-8081.txt is missing or empty; write the word into it, for example with > ~/nc-8081.txt"; fi

if [ "$val" = open ] || [ "$val" = closed ]; then
  pass 2
else
  fail 2 "the file must hold exactly one word, open or closed, in lowercase, and nothing else"
fi

if [ "$val" = "$now" ]; then
  pass 3
else
  fail 3 "the word does not match port 8081 now; run nc -zv 127.0.0.1 8081: the port is open when it says succeeded, and closed when the connection is refused"
fi
exit $rc
