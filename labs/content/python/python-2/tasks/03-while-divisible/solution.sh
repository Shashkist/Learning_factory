#!/bin/sh
cat > ~/divisible.py <<'EOS'
import sys

a = int(sys.argv[1])
b = int(sys.argv[2])
n = 1
while n % a != 0 or n % b != 0:
    n += 1
print(n)
EOS
