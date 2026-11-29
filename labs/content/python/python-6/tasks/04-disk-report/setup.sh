#!/bin/sh
# Task 04: ~/data with ten files of different sizes in three levels, and no ~/disk_report.py.
su student -s /bin/sh -c '
set -e
chmod u+rwx /home/student 2>/dev/null || true
cd /home/student
for x in data disk_report.py; do
  [ -L "$x" ] || chmod -R u+rwX "$x" 2>/dev/null || true
  rm -rf "$x"
done
mkdir -p data/photos data/docs/old
mk() { head -c "$2" /dev/zero | tr "\\0" a >"$1"; }
mk data/readme.txt 640
mk data/song.mp3 55432
mk data/backup.zip 61007
mk data/photos/beach.jpg 48213
mk data/photos/sunset.jpg 36870
mk data/photos/trip.png 22117
mk data/docs/report.pdf 15360
mk data/docs/slides.odp 12084
mk data/docs/old/draft.doc 9031
mk data/docs/old/notes.txt 4107
' </dev/null
exit $?
