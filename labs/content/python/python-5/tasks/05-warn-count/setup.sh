#!/bin/sh
# Task 05 setup (runs as root; safe to run again). log.txt is written twice: a pristine copy that
# only root can write, which the check compares with, and the student copy in the home folder (the
# student may edit it). warn-count.txt is removed whatever it is (file, link, FIFO, folder), so a
# second run goes back to failing.
S=/var/lib/lf-python5
umask 022
mkdir -p "$S" || exit 1
chmod 0755 "$S"
rm -rf -- "$S/log.txt"
cat > "$S/log.txt" <<'LAB_DATA'
2024-05-02 08:00:01 INFO service started on port 8080
2024-05-02 08:00:03 INFO loaded 12 plugins
2024-05-02 08:00:07 WARN disk usage at 71 percent
2024-05-02 08:01:12 INFO user dana logged in
2024-05-02 08:01:45 ERROR could not reach cache node-2
2024-05-02 08:02:10 WARN slow reply from node-2 WARN retry scheduled
2024-05-02 08:02:30 INFO retry succeeded
2024-05-02 08:03:02 INFO request /api/items took 120 ms
2024-05-02 08:03:44 WARNING certificate expires in 12 days
2024-05-02 08:04:15 INFO user omer logged in
2024-05-02 08:04:52 ERROR failed to write report.pdf
2024-05-02 08:05:20 WARN queue length 340
2024-05-02 08:06:01 INFO cleanup finished
2024-05-02 08:06:33 INFO reminder: warn users before the maintenance window
2024-05-02 08:07:09 WARN memory usage at 88 percent
2024-05-02 08:07:48 INFO user noa logged in
2024-05-02 08:08:30 ERROR timeout while calling payments
2024-05-02 08:09:12 WARN payments retry 1 of 3
2024-05-02 08:09:40 INFO payments retry succeeded
2024-05-02 08:10:05 INFO request /api/users took 85 ms
2024-05-02 08:11:22 INFO the warn level is set in settings
2024-05-02 08:12:03 ERROR disk full on /var/data
2024-05-02 08:12:30 WARN disk usage at 97 percent
2024-05-02 08:13:15 INFO cleanup started
2024-05-02 08:14:40 INFO cleanup finished, 3 GB freed
2024-05-02 08:15:02 WARNING slow query on table orders
2024-05-02 08:16:20 INFO user yossi logged in
2024-05-02 08:17:45 INFO service stopped
LAB_DATA
chmod 0644 "$S/log.txt" || exit 1
su student -s /bin/sh -c '
chmod u+rwx /home/student
set -e
cd /home/student
for f in warn-count.txt log.txt; do
  if [ -d "$f" ] && [ ! -L "$f" ]; then chmod -R u+rwx -- "$f" 2>/dev/null; fi
  rm -rf -- "$f"
done
cp /var/lib/lf-python5/log.txt log.txt
chmod 0644 log.txt
' </dev/null
exit $?
