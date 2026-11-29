#!/bin/sh
# Task 05: orders is down because port 5050 is held by a process named `batch-sync` (a student process that
# answers some other page). The root-owned log /var/log/lab-diag/orders.log says orders could not bind 5050,
# and does not name the holder. ~/blocker.txt is gone. Runs as root; safe to run again.
lib=/usr/local/lib/lab-diag
mkdir -p "$lib" || exit 1
chmod 755 "$lib"
cat > "$lib/serve.py" <<'PY' || exit 1
import http.server
import sys

port, body = int(sys.argv[1]), (sys.argv[2] + "\n").encode()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
PY
chmod 644 "$lib/serve.py"
ln -sf /usr/bin/python3 "$lib/batch-sync" || exit 1

# Everything in the home folder and every process is student's (root has no CAP_KILL here).
su student -s /bin/sh -c '
  rm -f /home/student/blocker.txt
  i=0
  while [ "$i" -lt 25 ]; do
    pkill -x batch-sync; pkill -x orders
    pids=$(ss -H -ltnp "sport = :5050" | grep -o "pid=[0-9]*" | cut -d= -f2)
    [ -n "$pids" ] && kill -9 $pids 2>/dev/null
    if ! pgrep -x batch-sync >/dev/null 2>&1 && ! pgrep -x orders >/dev/null 2>&1 \
      && [ -z "$(ss -H -ltn "sport = :5050")" ]; then break; fi
    sleep 0.2; i=$((i + 1))
  done
  exit 0
' </dev/null || exit 1

su student -s /bin/sh -c "
  cd /tmp || exit 1
  setsid nohup $lib/batch-sync $lib/serve.py 5050 'batch-sync: nightly sync is idle' >/dev/null 2>&1 </dev/null &
  exit 0
" </dev/null || exit 1

n=0
while ! curl -s -m 2 -o /dev/null http://127.0.0.1:5050/; do
  n=$((n + 1))
  if [ "$n" -ge 50 ]; then echo "the process on port 5050 did not start" >&2; exit 1; fi
  sleep 0.2
done

# The log of the orders service: it could not bind, and it does not say who holds the port.
mkdir -p /var/log/lab-diag || exit 1
chmod 755 /var/log/lab-diag
now=$(date '+%Y-%m-%d %H:%M:%S')
{
  printf '%s orders INFO  reading the configuration\n' "$now"
  printf '%s orders INFO  starting the orders service on port 5050\n' "$now"
  printf '%s orders ERROR bind 127.0.0.1:5050 failed: [Errno 98] Address already in use\n' "$now"
  printf '%s orders FATAL cannot listen on port 5050, the service exits\n' "$now"
} > /var/log/lab-diag/orders.log || exit 1
chmod 644 /var/log/lab-diag/orders.log
exit 0
