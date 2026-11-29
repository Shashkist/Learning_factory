#!/bin/sh
# Task 05: ~/blocker.txt holds the name of the process that holds port 5050 now.
# State only: the name comes from the live sockets. Student text is never printed.
rc=0
pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s %s\n' "$1" "$2"; rc=1; }
# "port name pid" of every listening TCP socket of student processes (root has no CAP_SYS_PTRACE, so ss -p runs as student)
socks() {
  su student -s /bin/sh -c "ss -H -ltnp" </dev/null 2>/dev/null | awk '{
    n = split($4, a, ":"); name = "-"; pid = "-"
    if (match($0, /\(\("[^"]*",pid=[0-9]+/)) { s = substr($0, RSTART + 3, RLENGTH - 3); split(s, b, "\",pid="); name = b[1]; pid = b[2] }
    print a[n], name, pid }'
}
# the value of an answer file (a regular file, at most 64 KiB): set only when the file holds exactly one non-empty line with one word
answer() {
  su student -s /bin/sh -c "test -f /home/student/$1 && head -c 65536 /home/student/$1" </dev/null 2>/dev/null | awk 'NF { n++; w = NF; v = $1 } END { if (n == 1 && w == 1) print v }'
}
has() { su student -s /bin/sh -c "test -f /home/student/$1 && test -s /home/student/$1" </dev/null 2>/dev/null; }

holder=$(socks | awk '$1 == 5050 && $2 != "-" { print $2; exit }')
val=$(answer blocker.txt)

if has blocker.txt; then pass 1; else fail 1 "~/blocker.txt is missing or empty; write the name into it, for example with > ~/blocker.txt"; fi

if [ -n "$val" ]; then
  pass 2
else
  fail 2 "the file must hold one word, the process name, and nothing else: no second line, no second word"
fi

if [ "$holder" = batch-sync ] && [ "$val" = batch-sync ]; then
  pass 3
elif [ -z "$holder" ]; then
  fail 3 "no process holds port 5050 now; press Restart to start the task again"
else
  fail 3 "that is not the name of the process that holds port 5050; orders is the service that is down, so look for who else listens there: ss -ltnp shows the process name on the line of port 5050, and case matters"
fi
exit $rc
