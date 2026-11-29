#!/bin/sh
# Task 03 setup: a clean start, no helpers.py and no main.py. Runs as root, the work is done as student.
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX helpers.py main.py __pycache__ 2>/dev/null || :
rm -rf helpers.py main.py __pycache__
' </dev/null
exit $?
