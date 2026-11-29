#!/bin/sh
# Task 01-write-tests: rebuild ~/slug from scratch with the given files, owned by student.
slugify=$(cat <<'SRC_EOF'
import re


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
SRC_EOF
)
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX slug 2>/dev/null || true
rm -rf slug
mkdir slug
printf "%s\n" "$1" >slug/slugify.py
' sh "$slugify" </dev/null
exit $?
