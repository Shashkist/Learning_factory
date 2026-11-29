#!/bin/sh
# Task 02-animals setup (runs as root; safe to run again): removes ~/animals.py whatever it is
# (file, link, FIFO, folder, even with no permissions), so a second run goes back to failing.
su student -s /bin/sh -c '
chmod u+rwx /home/student
set -e
cd /home/student
if [ -d animals.py ] && [ ! -L animals.py ]; then chmod -R u+rwX -- animals.py 2>/dev/null; fi
rm -rf -- animals.py
' </dev/null
exit $?
