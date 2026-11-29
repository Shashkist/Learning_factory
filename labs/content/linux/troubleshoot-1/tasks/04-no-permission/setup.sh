#!/bin/sh
# Task 04 setup: ~/tools/report.sh belongs to the student and has mode 000.
# Runs as root; the file is rewritten at every run.
su student -s /bin/sh -c '
set -e
umask 022
mkdir -p /home/student/tools
rm -f /home/student/tools/report.sh
cat > /home/student/tools/report.sh <<SH
#!/bin/sh
echo "report: 3 services ok"
SH
chmod 000 /home/student/tools/report.sh
' </dev/null
exit 0
