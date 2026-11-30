#!/bin/sh
cd ~ || exit 1
cat > avg.py <<'PY'
import csv

with open("sales.csv", newline="") as f:
    amounts = [float(row["amount"]) for row in csv.DictReader(f)]
print(sum(amounts) / len(amounts))
PY
python3 -B avg.py > avg.txt
