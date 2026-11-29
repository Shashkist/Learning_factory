#!/bin/sh
# Task 02 setup (runs as root; safe to run again). sales.csv is written twice: a pristine copy that
# only root can write, which the check compares with, and the student copy in the home folder (the
# student may edit it). big.csv is removed whatever it is (file, link, FIFO, folder), so a second
# run goes back to failing.
S=/var/lib/lf-python5
umask 022
mkdir -p "$S" || exit 1
chmod 0755 "$S"
rm -rf -- "$S/sales.csv"
cat > "$S/sales.csv" <<'LAB_DATA'
product,amount,region
Widget,12.50,north
"Cable, USB",150.00,north
Gadget,100.00,south
Adapter,45.75,east
Monitor,230.40,west
Mouse,18.20,south
Keyboard,99.99,east
Dock,120.10,north

LAB_DATA
chmod 0644 "$S/sales.csv" || exit 1
su student -s /bin/sh -c '
chmod u+rwx /home/student
set -e
cd /home/student
for f in big.csv sales.csv; do
  if [ -d "$f" ] && [ ! -L "$f" ]; then chmod -R u+rwx -- "$f" 2>/dev/null; fi
  rm -rf -- "$f"
done
cp /var/lib/lf-python5/sales.csv sales.csv
chmod 0644 sales.csv
' </dev/null
exit $?
