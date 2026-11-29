#!/bin/sh
cd ~ || exit 1
python3 -B -c '
import csv
import json

with open("users.csv", newline="") as f:
    users = list(csv.DictReader(f))
with open("users.json", "w") as f:
    json.dump(users, f, indent=2)
'
