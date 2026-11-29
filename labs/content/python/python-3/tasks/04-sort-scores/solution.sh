#!/bin/sh
cat > ~/scores.py <<'EOS'
import sys

pairs = []
for arg in sys.argv[1:]:
    name, score = arg.split(":")
    pairs.append((name, int(score)))

pairs.sort(key=lambda pair: pair[1], reverse=True)
for name, score in pairs:
    print(name, score)
EOS
