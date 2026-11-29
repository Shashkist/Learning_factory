#!/bin/sh
# Task 02: ONE process named `reports` listens on 9090 as student. Every setup restarts it, so its PID is new
# each time. ~/pid.txt is gone. Runs as root; safe to run again.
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
ln -sf /usr/bin/python3 "$lib/reports" || exit 1

# Everything in the home folder and every process is student's (root has no CAP_KILL here).
su student -s /bin/sh -c '
  rm -f /home/student/pid.txt
  i=0
  while [ "$i" -lt 25 ]; do
    pkill -x reports
    pids=$(ss -H -ltnp "sport = :9090" | grep -o "pid=[0-9]*" | cut -d= -f2)
    [ -n "$pids" ] && kill -9 $pids 2>/dev/null
    if ! pgrep -x reports >/dev/null 2>&1 && [ -z "$(ss -H -ltn "sport = :9090")" ]; then break; fi
    sleep 0.2; i=$((i + 1))
  done
  exit 0
' </dev/null || exit 1

su student -s /bin/sh -c "
  cd /tmp || exit 1
  setsid nohup $lib/reports $lib/serve.py 9090 'reports: daily totals' >/dev/null 2>&1 </dev/null &
  exit 0
" </dev/null || exit 1

n=0
while ! curl -s -m 2 -o /dev/null http://127.0.0.1:9090/; do
  n=$((n + 1))
  if [ "$n" -ge 50 ]; then echo "the reports service did not start" >&2; exit 1; fi
  sleep 0.2
done
exit 0
