#!/bin/sh
# Exam only: the commands that solve the task, run as student.
setsid nohup python3 /opt/lab-api/app.py >/tmp/lab-api.log 2>&1 </dev/null &
for i in $(seq 1 60); do curl -s -m 1 -o /dev/null http://127.0.0.1:5000/items && break; sleep 0.25; done
curl -s -m 5 http://127.0.0.1:5000/items > ~/items.txt
