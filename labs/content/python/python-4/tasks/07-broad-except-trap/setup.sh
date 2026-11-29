#!/bin/sh
# Task 07 setup: the starter ~/stats.py, which prints `no numbers` for good input (a misspelled name
# behind a catch-all). Runs as root; all the work is done as student, so a link that the student made
# cannot make root write somewhere else. Every run replaces the file, so the trap is back each time.
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX stats.py __pycache__ 2>/dev/null || :
rm -rf stats.py __pycache__
cat > stats.py <<"STARTER"
import sys


def average(values):
    try:
        total = sum(values)
        return totl / len(values)
    except Exception:
        return "no numbers"


if __name__ == "__main__":
    print(average([float(a) for a in sys.argv[1:]]))
STARTER
' </dev/null
exit $?
