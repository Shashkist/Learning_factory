#!/bin/sh
# Exam only: the commands that solve the task, run as student.
curl -s -m 5 http://127.0.0.1:5000/items | jq -r '.items[0].code' > ~/first-code.txt
