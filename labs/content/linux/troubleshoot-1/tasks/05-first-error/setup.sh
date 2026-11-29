#!/bin/sh
# Task 05 setup: ~/logs/orders.log (with the traps) and the decoy ~/logs/orders-staging.log; no ~/cause.txt.
# Runs as root; the files belong to the student and are rewritten at every run.
su student -s /bin/sh -c '
set -e
umask 022
mkdir -p /home/student/logs
cd /home/student/logs
cat > orders.log <<LOG
2024-03-05 09:58:02 INFO S1000 orders service started
2024-03-05 09:58:03 INFO S1001 loaded 12 routes
2024-03-05 10:01:17 INFO S1002 request received for order 5521
2024-03-05 10:02:11 WARN W0417 slow reply, retrying after upstream ERROR
2024-03-05 10:02:40 ERROR E1042 cannot connect to the orders database: connection refused
2024-03-05 10:02:41 INFO S1003 retrying in 5 seconds
2024-03-05 10:03:09 WARN W0418 queue length above 100
2024-03-05 10:04:22 ERROR E2003 queue overflow, dropping 17 messages
2024-03-05 10:05:00 INFO S1004 health check ok
LOG
cat > orders-staging.log <<LOG
2024-03-05 08:10:01 INFO S1000 orders-staging service started
2024-03-05 08:11:30 ERROR E1024 staging database is not reachable
2024-03-05 08:12:05 INFO S1003 retrying in 5 seconds
2024-03-05 08:13:44 ERROR E2003 queue overflow, dropping 3 messages
LOG
rm -rf /home/student/cause.txt
' </dev/null
exit 0
