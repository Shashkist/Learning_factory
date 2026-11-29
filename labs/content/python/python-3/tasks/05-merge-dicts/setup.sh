#!/bin/sh
su student -s /bin/sh -c '
set -e
cd /home/student
rm -f merge.py
' </dev/null
exit $?
