#!/bin/sh
# Task 03-raises: rebuild ~/raises from scratch with the given files, owned by student.
ages=$(cat <<'SRC_EOF'
def parse_age(text):
    digits = text[1:] if text.startswith("-") else text
    if not (digits.isascii() and digits.isdigit()):
        raise ValueError("not a number")
    n = int(text)
    if n < 0 or n > 150:
        raise ValueError("out of range")
    return n
SRC_EOF
)
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX raises 2>/dev/null || true
rm -rf raises
mkdir raises
printf "%s\n" "$1" >raises/ages.py
' sh "$ages" </dev/null
exit $?
