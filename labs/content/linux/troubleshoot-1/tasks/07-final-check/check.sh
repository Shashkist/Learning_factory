#!/bin/sh
# Task 07: reports has port 8085 in its config, the student can read and enter /srv/reports, the folder is not
# world-writable, and reports answers on 8085. State only. The folder is probed as the student (D45).
R=/srv/reports
ask() { curl -s -m 3 --max-filesize 65536 -w '|%{http_code}' "http://127.0.0.1:$1/" 2>/dev/null | head -c 65536 | tr -d '\n'; }
# up: a process started from the lab's own service file runs under that name (a student's look-alike does not count, except one started with exec -a; acceptable in a sudo lab)
up() { pgrep -f "^python3 /usr/local/lib/lf-lab/labsvc\\.py $1\$" >/dev/null 2>&1; }
conf_port() {
  sed -n 's/^[[:space:]]*port[[:space:]]*=[[:space:]]*\([0-9][0-9]*\)[[:space:]]*$/\1/p' "/etc/lab/$1.conf" 2>/dev/null | tail -n 1
}
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1 $2"; rc=1; }
rc=0
if [ "$(conf_port reports)" = "8085" ]; then
  pass 1
else
  fail 1 "the line port = ... in /etc/lab/reports.conf does not say 8085; edit it with sudo (look at the digits)"
fi
if su student -s /bin/sh -c "test -r $R && test -x $R" </dev/null >/dev/null 2>&1; then
  pass 2
else
  fail 2 "student cannot read and enter /srv/reports; the log says Permission denied: look at ls -ld /srv/reports and add the permissions that are missing"
fi
mode=$(stat -c %a "$R" 2>/dev/null)
case $mode in
  ''|*[!0-7]*) bits=2;;
  *) bits=$(( 0$mode & 002 ));;
esac
if [ "$bits" -eq 0 ]; then
  pass 3
else
  fail 3 "/srv/reports is writable by everybody (or missing); the service needs to read the folder, not to let all users write there"
fi
if up reports && [ "$(ask 8085)" = "reports ok|200" ]; then
  pass 4
else
  fail 4 "reports does not answer on port 8085; after fixing the config and the folder, restart it with labctl restart reports (a service reads its config only when it starts)"
fi
exit $rc
