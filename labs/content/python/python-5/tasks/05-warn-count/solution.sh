#!/bin/sh
cd ~ || exit 1
cat > warn_count.py <<'PY'
count = 0
with open("log.txt") as f:
    for line in f:
        if "WARN" in line:
            count += 1
print(count)
PY
python3 -B warn_count.py > warn-count.txt
