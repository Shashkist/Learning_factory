#!/bin/sh
# Task 05: ~/app.log, four days of an application log (ERROR, WARN and INFO lines, plus lines that do not count),
# and no ~/log_summary.py.
su student -s /bin/sh -c '
set -e
chmod u+rwx /home/student 2>/dev/null || true
cd /home/student
for x in log_summary.py app.log; do
  [ -L "$x" ] || chmod -R u+rwX "$x" 2>/dev/null || true
  rm -rf "$x"
done
printf "%s\n" \
  "2024-03-04 08:15:02 INFO service started" \
  "2024-03-04 08:15:09 INFO listening on port 8080" \
  "2024-03-04 09:41:30 WARN disk usage at 85 percent" \
  "2024-03-04 11:02:11 INFO user signed in" \
  "2024-03-04 11:02:45 DEBUG cache lookup took 3 ms" \
  "2024-03-05 07:59:58 INFO nightly job finished" \
  "2024-03-05 14:02:11 ERROR could not reach the database" \
  "2024-03-05 14:02:15 ERROR retry failed, ERROR count is 2" \
  "2024-03-05 14:03:00 WARNING this level name is not WARN" \
  "2024-03-05 14:05:42 INFO database is back" \
  "2024-03-05 14:06:01 INFO user signed in" \
  "" \
  "2024-03-06 10:10:10 WARN slow response from the mail server" \
  "2024-03-06 10:11:12 WARN slow response from the mail server" \
  "2024-03-06 10:30:00 INFO mail queue is empty" \
  "2024-03-07 06:00:00 INFO service restarted" \
  "2024-03-07 06:00:04 error this lower case line does not count" \
  "2024-03-07 18:45:20 ERROR out of memory" \
  >app.log
' </dev/null
exit $?
