#!/bin/sh
# Task 01: the webapp config says 8080, the app answers on 8080, nothing listens on 8081. State only.
# Ports come from /proc/net/tcp and from asking the app over HTTP (root has no CAP_SYS_PTRACE here).
listening() {
  awk -v p="$(printf '%04X' "$1")" '$4 == "0A" && substr($2, length($2) - 3) == p {f = 1} END {exit !f}' /proc/net/tcp /proc/net/tcp6 2>/dev/null
}
ask() { curl -s -m 3 --max-filesize 65536 -w '|%{http_code}' "http://127.0.0.1:$1/" 2>/dev/null | head -c 65536 | tr -d '\n'; }
# up: a process started from the lab's own service file runs under that name (a student's look-alike does not count, except one started with exec -a; acceptable in a sudo lab)
up() { pgrep -f "^python3 /usr/local/lib/lf-lab/labsvc\\.py $1\$" >/dev/null 2>&1; }
conf_port() {
  sed -n 's/^[[:space:]]*port[[:space:]]*=[[:space:]]*\([0-9][0-9]*\)[[:space:]]*$/\1/p' "/etc/lab/$1.conf" 2>/dev/null | tail -n 1
}
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1 $2"; rc=1; }
rc=0
if [ "$(conf_port webapp)" = "8080" ]; then
  pass 1
else
  fail 1 "the line port = ... in /etc/lab/webapp.conf does not say 8080; edit that line with sudo (a comment line does not change what the app does)"
fi
if up webapp && [ "$(ask 8080)" = "webapp ok|200" ]; then
  pass 2
else
  fail 2 "the webapp does not answer on port 8080; a config is read only when the app starts, so restart it with labctl restart webapp"
fi
if listening 8081; then
  fail 3 "something still listens on port 8081: the old process is still running; restart the app with labctl restart webapp"
else
  pass 3
fi
exit $rc
