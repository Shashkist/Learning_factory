#!/bin/sh
# Task 01 setup: a clean start, no safe_div.py. Runs as root, the work is done as student.
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX safe_div.py __pycache__ 2>/dev/null || :
rm -rf safe_div.py __pycache__
' </dev/null
exit $?
