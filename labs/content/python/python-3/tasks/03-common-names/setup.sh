#!/bin/sh
# Task 03: fresh random ~/a.txt and ~/b.txt (fake first names, three in common, neither a subset of
# the other) and no ~/common.py. The names are chosen as root, the files are written and removed as
# student.
pool="Dana Omer Noam Riva Lior Yoni Amir Maya Tomer Shira Gal Eden Ido Nitzan Roni Alon"
set -- $(printf '%s\n' $pool | shuf)
a=$(printf '%s\n' "$1" "$2" "$3" "$4" "$5" "$6" "$7" | shuf)
b=$(printf '%s\n' "$1" "$2" "$3" "$8" "$9" "${10}" "${11}" | shuf)
printf '%s\n' "$b" | su student -s /bin/sh -c '
set -e
cd /home/student
rm -f common.py
cat > b.txt
' || exit $?
printf '%s\n' "$a" | su student -s /bin/sh -c '
set -e
cd /home/student
cat > a.txt
'
exit $?
