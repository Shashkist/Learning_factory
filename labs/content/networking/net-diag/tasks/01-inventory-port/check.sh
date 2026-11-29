#!/bin/sh
# Task 01: ~/port.txt holds the port that the inventory service listens on now.
# State only: the ports come from the live sockets. Student text is never printed.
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

s=$(socks)
inv=$(printf '%s\n' "$s" | awk '$2 == "inventory" { print $1; exit }')
db=$(printf '%s\n' "$s" | awk '$2 == "inventory-db" { print $1; exit }')
val=$(answer port.txt)
# the port that setup chose for inventory (root-only file, new on every setup)
want=$(cat /usr/local/lib/lab-diag/inventory.port 2>/dev/null)

if has port.txt; then pass 1; else fail 1 "~/port.txt is missing or empty; write the port into it, for example with > ~/port.txt"; fi

case $val in
  ''|*[!0-9]*) fail 2 "the file must hold one number and nothing else: no words, no second line, no backslash; for example echo 8080 > ~/port.txt" ;;
  *) pass 2 ;;
esac

if [ -n "$want" ] && [ "$inv" = "$want" ] && [ "$val" = "$want" ]; then
  pass 3
elif [ -n "$db" ] && [ "$val" = "$db" ]; then
  fail 3 "that is the port of inventory-db, a different service; compare the whole process names in ss -ltnp"
else
  fail 3 "no process named inventory listens on that port; find the inventory line in ss -ltnp and take the number after the last colon of its Local Address"
fi
exit $rc
