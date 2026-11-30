#!/bin/sh
cd ~ || exit 1
cat > users.py <<'PY'
import csv
import json

with open("users.csv", newline="") as f:
    users = list(csv.DictReader(f))
with open("users.json", "w") as f:
    json.dump(users, f, indent=2)
PY
python3 -B users.py
