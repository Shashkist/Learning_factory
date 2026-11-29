#!/bin/sh
# Task 03: nothing listens on 8081 and ~/nc-8081.txt is gone. Whatever student left on 8081 is stopped.
# Runs as root; safe to run again.
# Everything in the home folder and every process is student's (root has no CAP_KILL here).
su student -s /bin/sh -c '
  rm -f /home/student/nc-8081.txt
  i=0
  while [ "$i" -lt 25 ]; do
    pids=$(ss -H -ltnp "sport = :8081" | grep -o "pid=[0-9]*" | cut -d= -f2)
    [ -z "$pids" ] && break
    kill -9 $pids 2>/dev/null
    sleep 0.2; i=$((i + 1))
  done
  exit 0
' </dev/null || exit 1
if ss -H -ltn "sport = :8081" | grep -q .; then
  echo "port 8081 is still in use by a process that is not student's" >&2
  exit 1
fi
exit 0
