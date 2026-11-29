#!/bin/sh
# Task 03: debug-trace.log is the same file (same inode), small, still written; the other logs are left alone.
# State only: stat and a second look at the size. Nothing is read from a process.
D=/var/log/lab
BIG=$D/debug-trace.log
size_of() {
  s=$(stat -c %s "$1" 2>/dev/null)
  case $s in
    ''|*[!0-9]*) echo -1;;
    *) echo "$s";;
  esac
}
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1 $2"; rc=1; }
rc=0
want=$(cat /var/lib/lf-lab/03-big-log.inode 2>/dev/null)
now=$(stat -c %i "$BIG" 2>/dev/null)
if [ -n "$want" ] && [ "$now" = "$want" ]; then
  pass 1
else
  fail 1 "debug-trace.log is not the original file any more (deleted and created again?): the writer keeps the old one open; empty the original in place with truncate (needs sudo)"
fi
s1=$(size_of "$BIG")
if [ "$s1" -ge 0 ] && [ "$s1" -lt 102400 ]; then
  pass 2
else
  fail 2 "debug-trace.log is still big (or missing); find the biggest file with du -a /var/log/lab | sort -n and empty it, without deleting it"
fi
sleep 1.5
s2=$(size_of "$BIG")
if [ "$s1" -ge 0 ] && [ "$s2" -gt "$s1" ]; then
  pass 3
else
  fail 3 "debug-trace.log does not grow any more: the writer must keep running and keep writing to the same file; do not stop it and do not delete the file"
fi
if [ "$(size_of $D/access.log)" -ge 2097152 ] && [ "$(size_of $D/audit.log)" -gt 0 ] && [ "$(size_of $D/error.log)" -gt 0 ]; then
  pass 4
else
  fail 4 "another log was emptied or removed (access.log, audit.log or error.log); they are evidence, leave them alone and empty only the biggest file"
fi
exit $rc
