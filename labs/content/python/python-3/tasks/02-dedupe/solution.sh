#!/bin/sh
cat > ~/dedupe.py <<'EOS'
import sys

seen = set()
result = []
for word in sys.argv[1:]:
    if word not in seen:
        seen.add(word)
        result.append(word)

print(" ".join(result))
EOS
