# Solution

```bash
cat > ~/log_summary.py <<'EOF'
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
EOF
python3 log_summary.py app.log
```

`split()` makes a list of words, so a blank or short line has fewer than three parts and is skipped. Testing `parts[2]` against the exact tuple counts only `ERROR`, `WARN` and `INFO`: `WARNING` is a different word, `error` has other letters, and a message that contains the word `ERROR` sits at a later position. `setdefault` creates the three counters at zero the first time a day shows up, so zero is always printed. The dates are written as `YYYY-MM-DD`, so sorting them as text puts the oldest day first.
