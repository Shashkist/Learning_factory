#!/bin/sh
# Task 02: ~/downloads with a mix of files (two have no extension, one has two dots) and no ~/organize.py.
su student -s /bin/sh -c '
set -e
chmod u+rwx /home/student 2>/dev/null || true
cd /home/student
for x in downloads organize.py; do
  [ -L "$x" ] || chmod -R u+rwX "$x" 2>/dev/null || true
  rm -rf "$x"
done
mkdir downloads
cd downloads
for f in holiday-photo.jpg beach-day.jpg invoice-march.pdf budget-plan.csv meeting-notes.txt song-demo.mp3 backup.tar.gz shopping-list todo; do
  printf "%s\n" "$f" >"$f"
done
' </dev/null
exit $?
