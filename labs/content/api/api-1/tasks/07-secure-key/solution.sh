#!/bin/sh
# Exam only: the commands that solve the task, run as student.
curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://127.0.0.1:5000/secure > ~/secure-codes.txt
curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H 'X-API-Key: lab-key-123' http://127.0.0.1:5000/secure >> ~/secure-codes.txt
curl -s -m 5 -H 'X-API-Key: lab-key-123' http://127.0.0.1:5000/secure > ~/secure.json
