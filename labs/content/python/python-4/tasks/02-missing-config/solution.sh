#!/bin/sh
cat > ~/read_config.py <<'EOS'
import sys

try:
    with open(sys.argv[1]) as f:
        print(f.readline().rstrip("\n"))
except FileNotFoundError:
    print("missing config")
EOS
