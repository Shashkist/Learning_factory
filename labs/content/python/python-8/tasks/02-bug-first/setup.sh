#!/bin/sh
# Task 02-bug-first: rebuild ~/bug from scratch with the given files, owned by student.
clamp=$(cat <<'SRC_EOF'
def clamp(value, low, high):
    if value < low:
        return low
    return value
SRC_EOF
)
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX bug 2>/dev/null || true
rm -rf bug
mkdir bug
printf "%s\n" "$1" >bug/clamp.py
' sh "$clamp" </dev/null
exit $?
