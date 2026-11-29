#!/bin/sh
cat > ~/stats.py <<'EOS'
import sys


def average(values):
    try:
        return sum(values) / len(values)
    except ZeroDivisionError:
        return "no numbers"


if __name__ == "__main__":
    print(average([float(a) for a in sys.argv[1:]]))
EOS
