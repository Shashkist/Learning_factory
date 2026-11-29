#!/bin/sh
# Task 04-instance-counter setup (runs as root; safe to run again): removes ~/counter.py whatever it is
# (file, link, FIFO, folder, even with no permissions), so a second run goes back to failing.
su student -s /bin/sh -c '
chmod u+rwx /home/student
set -e
cd /home/student
if [ -d counter.py ] && [ ! -L counter.py ]; then chmod -R u+rwX -- counter.py 2>/dev/null; fi
rm -rf -- counter.py
' </dev/null
exit $?
