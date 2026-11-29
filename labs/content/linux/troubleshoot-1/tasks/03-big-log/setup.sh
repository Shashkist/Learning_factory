#!/bin/sh
# Task 03 setup: root-owned logs in /var/log/lab, debug-trace.log is the biggest and a root process
# (lab-logwriter) keeps it open in append mode. Runs as root; safe to run again (one writer only).
D=/var/log/lab
S=/var/lib/lf-lab
mkdir -p "$D" "$S" /usr/local/lib/lf-lab || exit 1
chmod 1777 "$D"
chmod 0700 "$S"
cat > /usr/local/lib/lf-lab/lab-logwriter <<'WRITER_EOF'
#!/bin/sh
# lab-logwriter: appends a line to debug-trace.log about twice a second; the file stays open.
while :; do
  date '+%Y-%m-%d %H:%M:%S trace: worker heartbeat'
  sleep 0.5
done >> /var/log/lab/debug-trace.log
WRITER_EOF
chmod 0755 /usr/local/lib/lf-lab/lab-logwriter
# Stop an older writer (root's own process, so root may signal it) and wait until it is gone.
pkill -u 0 -f '/usr/local/lib/lf-lab/[l]ab-logwriter' >/dev/null 2>&1
i=0
while pgrep -u 0 -f '/usr/local/lib/lf-lab/[l]ab-logwriter' >/dev/null 2>&1 && [ "$i" -lt 20 ]; do
  i=$((i + 1))
  sleep 0.25
done
umask 022
rm -f "$D/debug-trace.log" "$D/access.log" "$D/audit.log" "$D/error.log"
yes '2024-03-05 10:00:00 debug cache refresh ok for key 1' | head -n 180000 > "$D/debug-trace.log"
yes '127.0.0.1 GET /index.html 200 512' | head -n 70000 > "$D/access.log"
yes '2024-03-05 10:00:00 audit login ok for user demo' | head -n 300 > "$D/audit.log"
yes '2024-03-05 10:00:00 error disk quota warning' | head -n 200 > "$D/error.log"
# The check compares the inode with this one: deleting and creating the file again must fail.
stat -c %i "$D/debug-trace.log" > "$S/03-big-log.inode" || exit 1
setsid nohup /usr/local/lib/lf-lab/lab-logwriter </dev/null >/dev/null 2>&1 &
sleep 1
exit 0
