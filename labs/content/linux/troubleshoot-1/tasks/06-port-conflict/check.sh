#!/bin/sh
# Task 06: shop-api stays on 9000, shop-metrics answers on 9100 and its config says 9100. State only.
# Services are asked over HTTP (root has no CAP_SYS_PTRACE here, so no process names).
ask() { curl -s -m 3 --max-filesize 65536 -w '|%{http_code}' "http://127.0.0.1:$1/" 2>/dev/null | head -c 65536 | tr -d '\n'; }
# up: a process started from the lab's own service file runs under that name (a student's look-alike does not count, except one started with exec -a; acceptable in a sudo lab)
up() { pgrep -f "^python3 /usr/local/lib/lf-lab/labsvc\\.py $1\$" >/dev/null 2>&1; }
conf_port() {
  sed -n 's/^[[:space:]]*port[[:space:]]*=[[:space:]]*\([0-9][0-9]*\)[[:space:]]*$/\1/p' "/etc/lab/$1.conf" 2>/dev/null | tail -n 1
}
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1 $2"; rc=1; }
rc=0
if [ "$(conf_port shop-api)" = "9000" ] && up shop-api && [ "$(ask 9000)" = "shop-api ok|200" ]; then
  pass 1
else
  fail 1 "shop-api must stay on port 9000 and keep answering there: do not move it and do not stop it; the service that is already running stays, the new one moves"
fi
if up shop-metrics && [ "$(ask 9100)" = "shop-metrics ok|200" ]; then
  pass 2
else
  fail 2 "shop-metrics does not answer on port 9100; after the config is changed, start it with labctl start shop-metrics and look at its log in /var/log/lab"
fi
if [ "$(conf_port shop-metrics)" = "9100" ]; then
  pass 3
else
  fail 3 "the line port = ... in /etc/lab/shop-metrics.conf does not say 9100; edit it with sudo"
fi
exit $rc
