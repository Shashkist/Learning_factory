#!/bin/sh
# Task 04 setup (runs as root; safe to run again). users.csv is written twice: a pristine copy that
# only root can write, which the check compares with, and the student copy in the home folder (the
# student may edit it). users.json is removed whatever it is (file, link, FIFO, folder), so a second
# run goes back to failing.
S=/var/lib/lf-python5
umask 022
mkdir -p "$S" || exit 1
chmod 0755 "$S"
rm -rf -- "$S/users.csv"
cat > "$S/users.csv" <<'LAB_DATA'
name,age,city
Dana Levi,29,Haifa
Omer Katz,34,Tel Aviv
Noa Barak,41,Eilat
Yossi Mizrahi,23,Haifa
LAB_DATA
chmod 0644 "$S/users.csv" || exit 1
su student -s /bin/sh -c '
chmod u+rwx /home/student
set -e
cd /home/student
for f in users.json users.csv; do
  if [ -d "$f" ] && [ ! -L "$f" ]; then chmod -R u+rwx -- "$f" 2>/dev/null; fi
  rm -rf -- "$f"
done
cp /var/lib/lf-python5/users.csv users.csv
chmod 0644 users.csv
' </dev/null
exit $?
