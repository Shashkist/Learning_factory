#!/bin/sh
# Task 03: ~/documents with three .txt files (set to noon on known days) and other files, and no ~/rename.py.
su student -s /bin/sh -c '
set -e
chmod u+rwx /home/student 2>/dev/null || true
cd /home/student
for x in documents rename.py; do
  [ -L "$x" ] || chmod -R u+rwX "$x" 2>/dev/null || true
  rm -rf "$x"
done
mkdir documents
cd documents
for f in notes.txt ideas.txt shopping.txt budget.csv; do
  printf "%s\n" "$f" >"$f"
done
mkdir old-stuff
printf "%s\n" "from last year" >old-stuff/trip.txt
touch -d "2024-03-05 12:00" notes.txt
touch -d "2023-11-20 12:00" ideas.txt
touch -d "2024-01-14 12:00" shopping.txt
touch -d "2024-02-02 12:00" budget.csv
touch -d "2022-08-09 12:00" old-stuff/trip.txt
' </dev/null
exit $?
