#!/bin/sh
# Task 03-ticket-str setup (runs as root; safe to run again): removes ~/ticket.py whatever it is
# (file, link, FIFO, folder, even with no permissions), so a second run goes back to failing.
su student -s /bin/sh -c '
chmod u+rwx /home/student
set -e
cd /home/student
if [ -d ticket.py ] && [ ! -L ticket.py ]; then chmod -R u+rwX -- ticket.py 2>/dev/null; fi
rm -rf -- ticket.py
' </dev/null
exit $?
