#!/bin/sh
# Exam only: the commands that solve the task, run as student.
curl -s -m 5 -o /dev/null -w '%{http_code}' -X DELETE http://127.0.0.1:5000/items/$(cat ~/delete-id.txt) > ~/delete-code.txt
