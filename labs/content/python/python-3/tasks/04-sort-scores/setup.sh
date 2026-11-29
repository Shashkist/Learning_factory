#!/bin/sh
su student -s /bin/sh -c '
set -e
cd /home/student
rm -f scores.py
' </dev/null
exit $?
