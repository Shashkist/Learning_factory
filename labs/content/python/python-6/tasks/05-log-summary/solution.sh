#!/bin/sh
cat > ~/log_summary.py <<'EOS'
import sys

days = {}
for line in open(sys.argv[1]):
    parts = line.split()
    if len(parts) < 3 or parts[2] not in ("ERROR", "WARN", "INFO"):
        continue
    counts = days.setdefault(parts[0], {"ERROR": 0, "WARN": 0, "INFO": 0})
    counts[parts[2]] += 1
for day in sorted(days):
    c = days[day]
    print(day, "ERROR=" + str(c["ERROR"]), "WARN=" + str(c["WARN"]), "INFO=" + str(c["INFO"]))
EOS
cd ~ && python3 log_summary.py app.log
