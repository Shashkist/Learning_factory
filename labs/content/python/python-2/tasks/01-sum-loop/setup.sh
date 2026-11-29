#!/bin/sh
su student -s /bin/sh -c '
set -e
cd /home/student
rm -rf sum.txt
' </dev/null
exit $?
