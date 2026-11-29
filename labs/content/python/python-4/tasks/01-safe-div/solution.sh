#!/bin/sh
cat > ~/safe_div.py <<'EOS'
import sys

a = int(sys.argv[1])
b = int(sys.argv[2])
try:
    print(a / b)
except ZeroDivisionError:
    print("cannot divide by zero")
EOS
