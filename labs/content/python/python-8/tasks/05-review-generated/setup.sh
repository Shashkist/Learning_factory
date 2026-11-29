#!/bin/sh
# Task 05-review-generated: rebuild ~/review from scratch with the given files, owned by student.
median=$(cat <<'SRC_EOF'
def median(values):
    """Return the median of a non-empty list of numbers."""
    if not values:
        raise ValueError("median of an empty list")
    values.sort()
    mid = len(values) // 2
    if len(values) % 2 == 1:
        return values[mid]
    return values[mid]
SRC_EOF
)
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX review 2>/dev/null || true
rm -rf review
mkdir review
printf "%s\n" "$1" >review/median.py
' sh "$median" </dev/null
exit $?
