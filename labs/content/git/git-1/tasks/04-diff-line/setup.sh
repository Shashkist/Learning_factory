#!/bin/sh
# Task 04 setup (runs as root; safe to run again). The lab's root cannot chown, so the repository is
# built by the student user. settings.conf has 8 key=value lines with random numbers; one line is
# changed in the working tree only. The new line, the old line and the sha256 of both versions of
# the file are kept in /var/lib/lf-git1, where only root can read, so the check can compare.
S=/var/lib/lf-git1
umask 077
mkdir -p "$S" || exit 1
chmod 0700 "$S"
rm -f -- "$S/diff-record"
script=$(cat <<'BUILD'
chmod u+rwx /home/student 2>/dev/null
cd /home/student || exit 1
for d in project .config/git .gitconfig changed-line.txt; do
  [ -e "$d" ] || [ -L "$d" ] || continue
  [ -L "$d" ] || chmod -R u+rwx -- "$d" 2>/dev/null
  rm -rf -- "$d"
done
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
umask 022
rnd() { od -An -N4 -tu4 /dev/urandom | tr -d ' \n'; }
key() {
  case $1 in
    1) echo port;; 2) echo timeout;; 3) echo retries;; 4) echo workers;;
    5) echo cache_ttl;; 6) echo max_conn;; 7) echo log_level;; *) echo pool_size;;
  esac
}
i=1
while [ "$i" -le 8 ]; do
  eval "n$i=$(( $(rnd) % 9000 + 100 ))"
  i=$((i + 1))
done
pick=$(( $(rnd) % 8 + 1 ))
eval "oldv=\$n$pick"
newv=$(( oldv + 1 + $(rnd) % 97 ))
emit() {
  i=1
  while [ "$i" -le 8 ]; do
    eval "v=\$n$i"
    [ "$i" = "$pick" ] && [ "$1" = new ] && v=$newv
    printf '%s=%s\n' "$(key "$i")" "$v"
    i=$((i + 1))
  done
}
mkdir project && cd project || exit 1
git init -q -b main </dev/null || exit 1
git config user.name "Lab Student" || exit 1
git config user.email "student@example.com" || exit 1
emit old > settings.conf
git add settings.conf </dev/null || exit 1
git commit -q -m "Add settings" </dev/null || exit 1
h0=$(sha256sum < settings.conf | cut -d' ' -f1)
emit new > settings.conf
h1=$(sha256sum < settings.conf | cut -d' ' -f1)
printf 'NEW %s=%s\n' "$(key "$pick")" "$newv"
printf 'OLD %s=%s\n' "$(key "$pick")" "$oldv"
printf 'H0 %s\nH1 %s\n' "$h0" "$h1"
BUILD
)
rec=$(su student -s /bin/sh -c "$script" </dev/null) || exit 1
for k in NEW OLD H0 H1; do
  printf '%s\n' "$rec" | grep -q "^$k ." || exit 1
done
printf '%s\n' "$rec" > "$S/diff-record" || exit 1
exit 0
