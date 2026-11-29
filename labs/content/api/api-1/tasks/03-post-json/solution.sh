#!/bin/sh
# Exam only: the commands that solve the task, run as student.
curl -s -m 5 -X POST -H 'Content-Type: application/json' -d '{"name": "tea-mug"}' http://127.0.0.1:5000/items | jq -r .id > ~/new-id.txt
