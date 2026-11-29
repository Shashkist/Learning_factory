#!/bin/sh
# Task 06-team-trap setup (runs as root; safe to run again): removes ~/team.py whatever it is
# (file, link, FIFO, folder, even with no permissions), so a second run goes back to failing.
su student -s /bin/sh -c '
chmod u+rwx /home/student
set -e
cd /home/student
if [ -d team.py ] && [ ! -L team.py ]; then chmod -R u+rwX -- team.py 2>/dev/null; fi
rm -rf -- team.py
' </dev/null
exit $?
