#!/bin/sh
# Task 02: ~/app/settings.json is valid JSON and keeps its four settings. State only.
# Root has the DAC override in this sudo lab: the file is read as the student by a fixed reader, root parses it.
content=$(su student -s /bin/sh -c 'f=/home/student/app/settings.json; if [ -f "$f" ] && [ ! -L "$f" ]; then head -c 65536 "$f" 2>/dev/null; fi' </dev/null 2>/dev/null)
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1 $2"; rc=1; }
rc=0
if printf '%s' "$content" | jq -es 'length == 1 and (.[0] | type == "object")' >/dev/null 2>&1; then
  pass 1
else
  fail 1 "~/app/settings.json is not valid JSON yet: run jq . ~/app/settings.json, the error names a line; the mistake is on that line or just before it"
fi
if printf '%s' "$content" | jq -es 'length == 1 and (.[0] | .service == "orders" and .workers == 4 and .log_level == "info" and .debug == false)' >/dev/null 2>&1; then
  pass 2
else
  fail 2 "the settings must stay service = orders, workers = 4, log_level = info, debug = false; fix the syntax only and keep the values"
fi
exit $rc
