#!/bin/sh
cd ~ || exit 1
python3 -B -c '
import csv

with open("sales.csv", newline="") as src, open("big.csv", "w", newline="") as out:
    reader = csv.DictReader(src)
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in reader:
        if float(row["amount"]) > 100:
            writer.writerow(row)
'
