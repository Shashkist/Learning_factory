#!/bin/sh
# Task 07 setup: reports has a wrong port and a closed data folder, so it cannot start.
# Runs as root; self-contained and safe to run again.
# The lab's service helper, installed again at every setup (the same bytes every time).
mkdir -p /usr/local/lib/lf-lab /usr/local/bin /etc/lab /var/log/lab || exit 1
chmod 1777 /var/log/lab
cat > /usr/local/lib/lf-lab/labsvc.py <<'LABSVC_EOF'
import os
import re
import signal
import socket
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

name = sys.argv[1]
log_path = "/var/log/lab/%s.log" % name


def log(text):
    try:
        with open(log_path, "a") as f:
            f.write("%s %s: %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), name, text))
    except OSError:
        pass


def die(text):
    log("ERROR " + text)
    sys.exit(1)


if os.getuid() == 0:
    die("refusing to run as root")
try:
    os.setsid()
except OSError:
    pass
signal.signal(signal.SIGHUP, signal.SIG_IGN)
try:
    with open("/etc/lab/%s.conf" % name) as f:
        lines = f.read().splitlines()
except OSError as e:
    die("cannot read /etc/lab/%s.conf: %s" % (name, e.strerror))
port = None
for line in lines:
    m = re.match(r"\s*port\s*=\s*([0-9]+)\s*$", line)
    if m:
        port = int(m.group(1))
if port is None:
    die("no 'port = N' line in /etc/lab/%s.conf" % name)
if not 1 <= port <= 65535:
    die("port %d is out of range" % port)
if name == "reports":
    try:
        os.listdir("/srv/reports")
        if not os.access("/srv/reports", os.X_OK):
            raise PermissionError(13, "Permission denied")
    except OSError as e:
        die("cannot use /srv/reports: %s" % e.strerror)
probe = socket.socket()
probe.settimeout(1)
if probe.connect_ex(("127.0.0.1", port)) == 0:
    die("port %d is already in use" % port)
probe.close()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        ok = self.path == "/"
        data = ((name + " ok") if ok else "not found").encode() + b"\n"
        self.send_response(200 if ok else 404)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


try:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
except (OSError, OverflowError) as e:
    die("cannot listen on port %d: %s" % (port, getattr(e, "strerror", None) or e))
server.daemon_threads = True
log("listening on 127.0.0.1:%d" % port)
server.serve_forever()
LABSVC_EOF
chmod 0644 /usr/local/lib/lf-lab/labsvc.py
cat > /usr/local/bin/labctl <<'LABCTL_EOF'
#!/bin/sh
# labctl: start, stop, restart or show the status of a lab service. Run it as yourself, not with sudo.
SVC_PY=/usr/local/lib/lf-lab/labsvc.py
usage() {
  echo "usage: labctl start|stop|restart|status webapp|shop-api|shop-metrics|reports" >&2
  exit 2
}
[ "$#" -eq 2 ] || usage
cmd=$1
svc=$2
case $svc in
  webapp|shop-api|shop-metrics|reports) ;;
  *) echo "labctl: unknown service: $svc" >&2; exit 2;;
esac
case $cmd in
  start|stop|restart|status) ;;
  *) usage;;
esac
if [ "$(id -u)" -eq 0 ]; then
  echo "labctl: run it as your own user, without sudo: a service must not run as root" >&2
  exit 1
fi
me=$(id -u)
alive() { pgrep -u "$me" -f "labsvc\\.py $svc\$" >/dev/null 2>&1; }
port_of() {
  sed -n 's/^[[:space:]]*port[[:space:]]*=[[:space:]]*\([0-9][0-9]*\)[[:space:]]*$/\1/p' "/etc/lab/$svc.conf" 2>/dev/null | tail -n 1
}
do_stop() {
  alive || return 0
  pkill -u "$me" -f "labsvc\\.py $svc\$" >/dev/null 2>&1
  i=0
  while alive && [ "$i" -lt 20 ]; do
    i=$((i + 1))
    sleep 0.25
  done
  if alive; then
    pkill -9 -u "$me" -f "labsvc\\.py $svc\$" >/dev/null 2>&1
    sleep 0.5
  fi
  if alive; then
    echo "labctl: could not stop $svc" >&2
    return 1
  fi
  echo "$svc stopped"
  return 0
}
do_start() {
  if alive; then
    echo "$svc is already running"
    return 0
  fi
  port=$(port_of)
  if [ -z "$port" ]; then
    echo "labctl: no 'port = N' line in /etc/lab/$svc.conf" >&2
    return 1
  fi
  nohup python3 "$SVC_PY" "$svc" </dev/null >>"/var/log/lab/$svc.log" 2>&1 &
  pid=$!
  i=0
  while [ "$i" -lt 24 ]; do
    if ! kill -0 "$pid" 2>/dev/null || grep -q '^State:[[:space:]]*Z' "/proc/$pid/status" 2>/dev/null; then
      echo "labctl: $svc failed to start: $(tail -n 1 "/var/log/lab/$svc.log" 2>/dev/null)" >&2
      echo "labctl: see /var/log/lab/$svc.log" >&2
      return 1
    fi
    body=$(curl -s -m 1 "http://127.0.0.1:$port/" 2>/dev/null)
    if [ "$body" = "$svc ok" ]; then
      echo "$svc started on port $port"
      return 0
    fi
    i=$((i + 1))
    sleep 0.25
  done
  echo "labctl: $svc did not answer on port $port in time; see /var/log/lab/$svc.log" >&2
  return 1
}
case $cmd in
  start) do_start; exit $?;;
  stop) do_stop; exit $?;;
  restart) do_stop || exit 1; do_start; exit $?;;
  status)
    if alive; then
      echo running
      exit 0
    fi
    echo "not running"
    exit 1;;
esac
LABCTL_EOF
chmod 0755 /usr/local/bin/labctl
# /srv/reports is the data folder of the reports service, closed (mode 000); the config port is wrong.
cat > /etc/lab/reports.conf <<'CONF_EOF'
# reports configuration
name = reports
port = 8805
CONF_EOF
chmod 0644 /etc/lab/reports.conf
setmode() { chmod "$1" /srv/reports 2>/dev/null || su student -s /bin/sh -c "chmod $1 /srv/reports" </dev/null >/dev/null 2>&1; }
mkdir -p /srv/reports 2>/dev/null
chown root:root /srv/reports >/dev/null 2>&1
setmode 755
[ -f /srv/reports/index.txt ] || printf 'monthly reports go here\n' > /srv/reports/index.txt 2>/dev/null
# Stop what runs and clear the old log (as the student: root has no CAP_KILL here).
su student -s /bin/sh -c '/usr/local/bin/labctl stop reports; : > /var/log/lab/reports.log; exit 0' </dev/null >/dev/null 2>&1
setmode 000
# One start attempt: it fails on the closed folder and leaves "Permission denied" in the log.
su student -s /bin/sh -c '/usr/local/bin/labctl start reports; exit 0' </dev/null >/dev/null 2>&1
exit 0
