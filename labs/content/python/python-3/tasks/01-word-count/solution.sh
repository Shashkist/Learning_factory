#!/bin/sh
cat > ~/wordcount.py <<'EOS'
import sys

counts = {}
for word in open(sys.argv[1]).read().split():
    counts[word] = counts.get(word, 0) + 1

print(max(counts, key=counts.get))
EOS
