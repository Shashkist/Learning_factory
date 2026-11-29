#!/bin/sh
cd ~ || exit 1
python3 -B -c '
import csv

with open("sales.csv", newline="") as f:
    amounts = [float(row["amount"]) for row in csv.DictReader(f)]
print(sum(amounts) / len(amounts))
' > avg.txt
