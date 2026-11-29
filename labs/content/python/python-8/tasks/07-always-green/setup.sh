#!/bin/sh
# Task 07-always-green: rebuild ~/trap from scratch with the given files, owned by student.
discount=$(cat <<'SRC_EOF'
def discount(price, percent):
    if percent < 0 or percent > 100:
        raise ValueError("percent must be between 0 and 100")
    return price * (100 - percent) / 100
SRC_EOF
)
testdiscount=$(cat <<'SRC_EOF'
from discount import discount


def test_discount():
    discount(200, 25)
SRC_EOF
)
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX trap 2>/dev/null || true
rm -rf trap
mkdir trap
printf "%s\n" "$1" >trap/discount.py
printf "%s\n" "$2" >trap/test_discount.py
' sh "$discount" "$testdiscount" </dev/null
exit $?
