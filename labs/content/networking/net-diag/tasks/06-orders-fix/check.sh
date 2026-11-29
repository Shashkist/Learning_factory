#!/bin/sh
# Task 06: the blocker is stopped, the real orders service answers on 5050, and ~/orders-reply.txt is its page.
# The listener and the page are asked live, here: a hand-written reply or a fake server does not pass.
# The real page is "orders ok" and a token that setup made; the token is not asked of the student, so a typed page cannot match.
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

want="orders ok $(cat /usr/local/lib/lab-diag/orders.token 2>/dev/null)"
page=$(curl -s -m 5 --max-filesize 65536 http://127.0.0.1:5050/ </dev/null 2>/dev/null | head -c 65536)
name=$(socks | awk '$1 == 5050 { print $2; exit }')
reply=$(su student -s /bin/sh -c 'test -f /home/student/orders-reply.txt && head -c 65536 /home/student/orders-reply.txt' </dev/null 2>/dev/null)

if su student -s /bin/sh -c 'pgrep -x batch-sync' </dev/null >/dev/null 2>&1; then
  fail 1 "the process that blocked port 5050 still runs; stop it, with pkill NAME or kill PID (the name and the PID are in ss -ltnp)"
else
  pass 1
fi

live=no
if [ "$name" = orders ] && [ "$page" = "$want" ]; then live=yes; fi

if [ "$live" = yes ]; then
  pass 2
else
  fail 2 "the orders service does not answer on port 5050; start it with ~/orders/start.sh once the port is free, and read what it prints"
fi

if [ "$live" = yes ] && [ "$reply" = "$page" ]; then
  pass 3
else
  fail 3 "~/orders-reply.txt is missing or is not the page of orders now; save it with curl -s (no -i) http://127.0.0.1:5050/ > ~/orders-reply.txt, after orders answers"
fi
exit $rc
