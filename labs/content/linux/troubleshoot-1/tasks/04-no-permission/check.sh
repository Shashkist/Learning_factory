#!/bin/sh
# Task 04: ~/tools/report.sh runs as the student and prints the report, is not writable by group or others,
# and keeps its content. State only. The student's file is run and read as the student (D45, D52).
F=/home/student/tools/report.sh
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1 $2"; rc=1; }
rc=0
out=$(su student -s /bin/sh -c "if [ -f $F ] && [ ! -L $F ]; then o=\$(timeout 5 $F 2>/dev/null); r=\$?; printf '%s' \"\$o\" | head -c 65536; exit \$r; fi; exit 1" </dev/null 2>/dev/null)
ran=$?
if [ "$ran" -eq 0 ] && [ "$out" = "report: 3 services ok" ]; then
  pass 1
else
  fail 1 "report.sh does not run as student and print report: 3 services ok; look at ls -l ~/tools/report.sh: a script needs the read permission and the execute permission for its owner"
fi
mode=$(su student -s /bin/sh -c "stat -c %a $F" </dev/null 2>/dev/null)
case $mode in
  ''|*[!0-7]*) bits=2;;
  *) bits=$(( 0$mode & 022 ));;
esac
if [ "$bits" -eq 0 ]; then
  pass 2
else
  fail 2 "report.sh must not be writable by the group or by others (or is missing); give the owner what it needs, not everybody"
fi
got=$(su student -s /bin/sh -c "if [ -f $F ] && [ ! -L $F ]; then head -c 65536 $F 2>/dev/null; fi" </dev/null 2>/dev/null)
want='#!/bin/sh
echo "report: 3 services ok"'
if [ "$got" = "$want" ]; then
  pass 3
else
  fail 3 "the content of report.sh changed, or it cannot be read yet (a file needs the read permission to be read); keep both original lines"
fi
exit $rc
