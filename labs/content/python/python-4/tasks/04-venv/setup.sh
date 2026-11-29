#!/bin/sh
# Task 04 setup: a fresh ~/proj (owned by student) with report.py and no .venv and no report.txt.
# Runs as root. report.py carries a random value that this run picks; root keeps that value and the
# checksum of the file in /var/lib/lf-lab (root only, mode 0700), where the check reads them. The work
# in the student's home is done as student, so a link that the student made cannot make root write
# somewhere else. Every run gives report.py a new value, so a report from an earlier run is stale.
S=/var/lib/lf-lab
mkdir -p "$S" || exit 1
chmod 0700 "$S" || exit 1
tok=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
[ -n "$tok" ] || exit 1
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX proj 2>/dev/null || :
rm -rf proj
mkdir proj
cat > proj/report.py <<"PY"
import hashlib
import os
import sys

KEY = "@KEY@"
here = os.path.dirname(os.path.abspath(__file__))
prefix = sys.prefix
exe = sys.executable
lines = [
    "prefix=" + prefix,
    "base_prefix=" + sys.base_prefix,
    "executable=" + exe,
    "version=" + sys.version.split()[0],
    "proof=" + hashlib.sha256((KEY + ":" + prefix + ":" + exe).encode()).hexdigest(),
]
with open(os.path.join(here, "report.txt"), "w") as f:
    f.write("\n".join(lines) + "\n")
print("report written to", os.path.join(here, "report.txt"))
PY
sed -i "s/@KEY@/$0/" proj/report.py
' "$tok" </dev/null || exit 1
sum=$(su student -s /bin/sh -c 'sha256sum < /home/student/proj/report.py' </dev/null | cut -d' ' -f1)
[ -n "$sum" ] || exit 1
printf '%s\n' "$tok" > "$S/04-venv.key" || exit 1
printf '%s\n' "$sum" > "$S/04-venv.sum" || exit 1
chmod 0600 "$S/04-venv.key" "$S/04-venv.sum"
exit 0
