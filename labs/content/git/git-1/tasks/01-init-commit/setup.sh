#!/bin/sh
# Task 01 setup (runs as root; safe to run again). The lab's root cannot chown, so everything in the
# home folder is made by the student user itself. ~/project is rebuilt: only README.md, no .git.
# A global Git identity is removed so it cannot hide the task.
su student -s /bin/sh -c '
cd /home/student || exit 1
chmod u+rwx . 2>/dev/null
for d in project .config/git; do
  [ -e "$d" ] || [ -L "$d" ] || continue
  [ -L "$d" ] || chmod -R u+rwx -- "$d" 2>/dev/null
  rm -rf -- "$d"
done
rm -rf -- .gitconfig
mkdir project || exit 1
printf "# Demo project\n" > project/README.md
' </dev/null
exit $?
