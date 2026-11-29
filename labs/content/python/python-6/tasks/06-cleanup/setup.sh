#!/bin/sh
# Task 06: ~/scratch with files of different ages (four older than 7 days, four younger than 6), one folder, and
# no ~/cleanup.py.
su student -s /bin/sh -c '
set -e
chmod u+rwx /home/student 2>/dev/null || true
cd /home/student
for x in scratch cleanup.py; do
  [ -L "$x" ] || chmod -R u+rwX "$x" 2>/dev/null || true
  rm -rf "$x"
done
mkdir -p scratch/cache
for f in old-report.txt ancient.csv build.log today.txt draft.md cache/index cache/thumbs.db; do
  printf "%s\n" "$f" >"scratch/$f"
done
touch -d "20 days ago" scratch/old-report.txt
touch -d "30 days ago" scratch/ancient.csv
touch -d "12 days ago" scratch/build.log
touch -d "9 days ago" scratch/cache/index
touch -d "1 day ago" scratch/today.txt
touch -d "2 days ago" scratch/draft.md
touch -d "4 days ago" scratch/cache/thumbs.db
' </dev/null
exit $?
