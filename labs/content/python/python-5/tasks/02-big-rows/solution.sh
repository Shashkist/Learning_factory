#!/bin/sh
cd ~ || exit 1
cat > big.py <<'PY'
import csv

with open("sales.csv", newline="") as src, open("big.csv", "w", newline="") as out:
    reader = csv.DictReader(src)
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames)
    writer.writeheader()
    for row in reader:
        if float(row["amount"]) > 100:
            writer.writerow(row)
PY
python3 -B big.py
