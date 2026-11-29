#!/bin/sh
# Task 05 setup: a clean start, no age.py. Runs as root, the work is done as student.
su student -s /bin/sh -c '
set -e
cd /home/student
rm -rf age.py __pycache__
' </dev/null
exit $?
