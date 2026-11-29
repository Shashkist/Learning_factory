#!/bin/sh
cat > ~/common.py <<'EOS'
import sys


def names(path):
    return {line.strip() for line in open(path) if line.strip()}


for name in sorted(names(sys.argv[1]) & names(sys.argv[2])):
    print(name)
EOS
