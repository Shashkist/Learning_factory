#!/bin/sh
# Task 03 setup (runs as root; safe to run again). config.json is the file the student changes, so
# the pristine copy that only root can write is what the check compares with, and the student copy
# in the home folder is put back to the original each time (whatever is there now: file, link,
# FIFO or folder).
S=/var/lib/lf-python5
umask 022
mkdir -p "$S" || exit 1
chmod 0755 "$S"
rm -rf -- "$S/config.json"
cat > "$S/config.json" <<'LAB_DATA'
{
  "app": "inventory-tool",
  "version": "2.4.1",
  "debug": true,
  "port": 8080,
  "timeout": 2.5,
  "tags": [
    "alpha",
    "beta",
    "internal"
  ],
  "database": {
    "host": "localhost",
    "port": 5432,
    "ssl": true
  }
}
LAB_DATA
chmod 0644 "$S/config.json" || exit 1
su student -s /bin/sh -c '
chmod u+rwx /home/student
set -e
cd /home/student
for f in config.json; do
  if [ -d "$f" ] && [ ! -L "$f" ]; then chmod -R u+rwx -- "$f" 2>/dev/null; fi
  rm -rf -- "$f"
done
cp /var/lib/lf-python5/config.json config.json
chmod 0644 config.json
' </dev/null
exit $?
