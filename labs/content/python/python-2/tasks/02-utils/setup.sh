#!/bin/sh
su student -s /bin/sh -c '
set -e
cd /home/student
rm -rf utils.py
' </dev/null
exit $?
