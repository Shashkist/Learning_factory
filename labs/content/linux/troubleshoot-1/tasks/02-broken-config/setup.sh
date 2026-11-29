#!/bin/sh
# Task 02 setup: ~/app/settings.json is missing a comma (jq names the line).
# Runs as root; the file belongs to the student and is rewritten at every run.
su student -s /bin/sh -c '
set -e
umask 022
mkdir -p /home/student/app
rm -f /home/student/app/settings.json
cat > /home/student/app/settings.json <<JSON
{
  "service": "orders",
  "workers": 4
  "log_level": "info",
  "debug": false
}
JSON
' </dev/null
exit 0
