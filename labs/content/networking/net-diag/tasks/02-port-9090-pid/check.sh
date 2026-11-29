#!/bin/sh
# Task 02: ~/pid.txt holds the PID of the process that listens on port 9090 now.
# State only: the PID comes from the live sockets. Student text is never printed.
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

pid=$(socks | awk '$1 == 9090 && $3 != "-" { print $3; exit }')
val=$(answer pid.txt)

if has pid.txt; then pass 1; else fail 1 "~/pid.txt is missing or empty; write the PID into it, for example with > ~/pid.txt"; fi

case $val in
  ''|*[!0-9]*) fail 2 "the file must hold one number and nothing else: no words, no second line, no backslash" ;;
  *) pass 2 ;;
esac

if [ -n "$pid" ] && [ "$val" = "$pid" ]; then
  pass 3
elif [ -z "$pid" ]; then
  fail 3 "nothing listens on port 9090 now; the service was stopped, press Restart to start the task again"
else
  fail 3 "that is not the PID of the process on port 9090; ss -ltnp shows it as pid=NUMBER on the line of port 9090, and the PID changes whenever the service restarts"
fi
exit $rc
