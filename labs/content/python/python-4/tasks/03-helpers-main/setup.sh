#!/bin/sh
# Task 03 setup: a clean start, no helpers.py and no main.py. Runs as root, the work is done as student.
su student -s /bin/sh -c '
set -e
cd /home/student
rm -rf helpers.py main.py __pycache__
' </dev/null
exit $?
