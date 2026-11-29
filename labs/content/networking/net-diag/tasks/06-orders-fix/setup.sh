#!/bin/sh
# Task 06: same starting state as task 05 (built here on its own): orders is down, `batch-sync` holds 5050,
# the root-owned log /var/log/lab-diag/orders.log explains the refusal. Also ~/orders/start.sh, which starts
# the orders service and returns once it answers, or exits non-zero when the port is held.
# The page of orders is "orders ok" and a fresh random token (new on every setup).
# ~/orders-reply.txt is gone. Runs as root; safe to run again.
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
for n in batch-sync orders; do ln -sf /usr/bin/python3 "$lib/$n" || exit 1; done
head -c 8 /dev/urandom | od -An -tx1 | tr -d ' \n' > "$lib/orders.token" || exit 1
chmod 644 "$lib/orders.token"

# Everything in the home folder and every process is student's (root has no CAP_KILL here).
su student -s /bin/sh -c '
  rm -f /home/student/orders-reply.txt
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

# The start script of the orders service, owned by student.
su student -s /bin/sh -c 'mkdir -p /home/student/orders && cat > /home/student/orders/start.sh && chmod 755 /home/student/orders/start.sh' <<'START' || exit 1
#!/bin/sh
# Starts the orders service in the background (port 5050) and returns when it answers.
lib=/usr/local/lib/lab-diag
if ss -H -ltn 'sport = :5050' | grep -q .; then
  echo "orders: cannot bind 127.0.0.1:5050: Address already in use (see /var/log/lab-diag/orders.log)" >&2
  exit 1
fi
cd /tmp || exit 1
setsid nohup "$lib/orders" "$lib/serve.py" 5050 "orders ok $(cat "$lib/orders.token")" >/dev/null 2>&1 </dev/null &
i=0
while [ "$i" -lt 25 ]; do
  if curl -s -m 2 http://127.0.0.1:5050/ | grep -q '^orders ok'; then
    echo "orders: started, answering on port 5050"
    exit 0
  fi
  sleep 0.2
  i=$((i + 1))
done
echo "orders: did not start" >&2
exit 1
START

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
