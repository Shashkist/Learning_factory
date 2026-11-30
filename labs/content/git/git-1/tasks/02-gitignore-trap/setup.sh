#!/bin/sh
# Task 02 setup (runs as root; safe to run again). The lab's root cannot chown, so the repository is
# built by the student user. The sha256 of app.log (random content) is kept in /var/lib/lf-git1,
# where only root can read, so the check can tell that app.log was not replaced.
S=/var/lib/lf-git1
umask 077
mkdir -p "$S" || exit 1
chmod 0700 "$S"
rm -f -- "$S/app-log.sha"
script=$(cat <<'BUILD'
chmod u+rwx /home/student 2>/dev/null
cd /home/student || exit 1
for d in project .config/git .gitconfig; do
  [ -e "$d" ] || [ -L "$d" ] || continue
  [ -L "$d" ] || chmod -R u+rwx -- "$d" 2>/dev/null
  rm -rf -- "$d"
done
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
umask 022
r1=$(od -An -N4 -tu4 /dev/urandom | tr -d ' \n')
r2=$(od -An -N3 -tu4 /dev/urandom | tr -d ' \n')
mkdir project && cd project || exit 1
git init -q -b main </dev/null || exit 1
git config user.name "Lab Student" || exit 1
git config user.email "student@example.com" || exit 1
printf '# Demo project\n' > README.md
printf 'print("demo app")\n' > app.py
git add README.md app.py </dev/null || exit 1
git commit -q -m "Add README" </dev/null || exit 1
printf 'ERROR connection refused, request %s\nINFO retry in %s ms\n' "$r1" "$r2" > app.log
git add app.log </dev/null || exit 1
sha256sum < app.log | cut -d' ' -f1
BUILD
)
sum=$(su student -s /bin/sh -c "$script" </dev/null) || exit 1
case $sum in
  ????????????????????????????????????????????????????????????????) ;;
  *) exit 1;;
esac
printf '%s\n' "$sum" > "$S/app-log.sha" || exit 1
exit 0
