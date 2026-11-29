#!/bin/sh
cd ~ || exit 1
python3 -B -c '
count = 0
with open("log.txt") as f:
    for line in f:
        if "WARN" in line:
            count += 1
print(count)
' > warn-count.txt
