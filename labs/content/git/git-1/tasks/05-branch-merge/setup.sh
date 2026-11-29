#!/bin/sh
# Task 05 setup (runs as root; safe to run again). The lab's root cannot chown, so the repository is
# built by the student user: branch main, commits Add README and Add app.py, a clean working tree.
su student -s /bin/sh -c '
cd /home/student || exit 1
chmod u+rwx . 2>/dev/null
for d in project .config/git; do
  [ -e "$d" ] || [ -L "$d" ] || continue
  [ -L "$d" ] || chmod -R u+rwx -- "$d" 2>/dev/null
  rm -rf -- "$d"
done
rm -rf -- .gitconfig
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
umask 022
mkdir project && cd project || exit 1
git init -q -b main </dev/null || exit 1
git config user.name "Lab Student" || exit 1
git config user.email "student@example.com" || exit 1
printf "# Demo project\n" > README.md
git add README.md </dev/null && git commit -q -m "Add README" </dev/null || exit 1
printf "print(\"demo app\")\n" > app.py
git add app.py </dev/null && git commit -q -m "Add app.py" </dev/null || exit 1
' </dev/null
exit $?
