#!/bin/sh
# Exam only: the commands that solve the task, run as student.
curl -s -m 5 -X PUT -H 'Content-Type: application/json' -d '{"name": "renamed-mug"}' http://127.0.0.1:5000/items/$(cat ~/item-id.txt)
