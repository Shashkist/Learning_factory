#!/bin/sh
# Task 01-bank-account setup (runs as root; safe to run again): removes ~/bank.py whatever it is
# (file, link, FIFO, folder, even with no permissions), so a second run goes back to failing.
su student -s /bin/sh -c '
chmod u+rwx /home/student
set -e
cd /home/student
if [ -d bank.py ] && [ ! -L bank.py ]; then chmod -R u+rwX -- bank.py 2>/dev/null; fi
rm -rf -- bank.py
' </dev/null
exit $?
