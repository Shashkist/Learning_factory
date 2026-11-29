#!/bin/sh
# Task 01: two small services run as student on random ports in 20000..29999 (fresh on every setup):
# `inventory` and, as the trap, `inventory-db`. Their process names come from symlinks to python3.
# ~/port.txt is gone. Runs as root; safe to run again.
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
for n in inventory inventory-db; do ln -sf /usr/bin/python3 "$lib/$n" || exit 1; done

# Everything in the home folder and every process is student's (root has no CAP_KILL here).
su student -s /bin/sh -c '
  rm -f /home/student/port.txt
  i=0
  while [ "$i" -lt 25 ]; do
    pkill -x inventory; pkill -x inventory-db
    pids=$(ss -H -ltnp | grep inventory | grep -o "pid=[0-9]*" | cut -d= -f2)
    [ -n "$pids" ] && kill -9 $pids 2>/dev/null
    if ! pgrep -x inventory >/dev/null 2>&1 && ! pgrep -x inventory-db >/dev/null 2>&1       && [ -z "$(ss -H -ltnp | grep inventory)" ]; then break; fi
    sleep 0.2; i=$((i + 1))
  done
  exit 0
' </dev/null || exit 1

free_port() {
  while :; do
    p=$(shuf -i 20000-29999 -n 1)
    [ "$p" != "$1" ] && ! ss -H -ltn "sport = :$p" | grep -q . && { echo "$p"; return; }
  done
}
inv=$(free_port 0)
db=$(free_port "$inv")
(umask 077; printf '%s' "$inv" > "$lib/inventory.port") || exit 1
chmod 600 "$lib/inventory.port"

su student -s /bin/sh -c "
  cd /tmp || exit 1
  setsid nohup $lib/inventory $lib/serve.py $inv 'inventory: stock levels' >/dev/null 2>&1 </dev/null &
  setsid nohup $lib/inventory-db $lib/serve.py $db 'inventory-db: storage engine' >/dev/null 2>&1 </dev/null &
  exit 0
" </dev/null || exit 1

for p in "$inv" "$db"; do
  n=0
  while ! curl -s -m 2 -o /dev/null "http://127.0.0.1:$p/"; do
    n=$((n + 1))
    if [ "$n" -ge 50 ]; then echo "a service did not start on port $p" >&2; exit 1; fi
    sleep 0.2
  done
done
exit 0
