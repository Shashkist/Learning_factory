#!/bin/sh
# Task 02 setup: ~/app.conf with a few fake settings, no read_config.py. Runs as root; all the work
# is done as student, so a link that the student made cannot make root write somewhere else.
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX read_config.py app.conf __pycache__ 2>/dev/null || :
rm -rf read_config.py app.conf __pycache__
cat > app.conf <<"CONF"
app_name=demo-shop
port=8080
mode=practice
log_level=info
CONF
' </dev/null
exit $?
