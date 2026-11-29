#!/bin/sh
cat > ~/merge.py <<'EOS'
import sys


def parse(text):
    return dict(pair.split("=", 1) for pair in text.split(",") if pair)


merged = {**parse(sys.argv[1]), **parse(sys.argv[2])}
print(",".join(f"{key}={value}" for key, value in merged.items()))
EOS
