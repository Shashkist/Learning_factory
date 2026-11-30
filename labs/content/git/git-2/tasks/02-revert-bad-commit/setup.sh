#!/bin/sh
# Task 02 setup (runs as root; safe to run again). The lab's root cannot chown, so the whole
# repository is built by the student user through su. main has four commits; the third one (Enable debug mode) is the bad one.
# Hashes the check compares with are kept in /var/lib/lf-git2, where only root can write.
# Hashes, dates and the marked values differ in every run.
S=/var/lib/lf-git2/t02
umask 077
mkdir -p /var/lib/lf-git2 "$S" || exit 1
chmod 0700 /var/lib/lf-git2 "$S"
rm -f -- "$S"/*
script=$(cat <<'BUILD'
chmod u+rwx /home/student 2>/dev/null
cd /home/student || exit 1
chmod u+rwx .config 2>/dev/null
if [ -L project ] || { [ -e project ] && [ ! -d project ]; }; then rm -f -- project; fi
for d in .git .gitconfig .config/git; do
  [ -e "$d" ] || [ -L "$d" ] || continue
  [ -L "$d" ] || chmod -R u+rwx -- "$d" 2>/dev/null
  rm -rf -- "$d"
done
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
umask 022
r=$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')
t=$(( $(date +%s) - 100000 - r % 5000000 ))
d4() { printf '%04d' $(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % 10000 )); }
c() {
  GIT_AUTHOR_DATE="$t +0000" GIT_COMMITTER_DATE="$t +0000" git commit -q -m "$1" </dev/null || exit 1
  t=$((t + 61))
}
# A shell kept open in ~/project must survive: rebuild a real folder in place, never delete it.
if [ -d project ]; then
  chmod -R u+rwx -- project 2>/dev/null
  find project -mindepth 1 -delete || exit 1
else
  mkdir project || exit 1
fi
cd project || exit 1
git init -q -b main </dev/null || exit 1
git config user.name "Lab Student" || exit 1
git config user.email "student@example.com" || exit 1
printf '# Demo project\n' > README.md
git add README.md </dev/null && c "Add README"
printf 'print("demo app")\nDEBUG = False\n' > app.py
git add app.py </dev/null && c "Add app.py"
good=$(git rev-parse HEAD:app.py </dev/null)
printf 'print("demo app")\nDEBUG = True  # build %s\n' "$(d4)" > app.py
git add app.py </dev/null && c "Enable debug mode"
bad=$(git rev-parse HEAD </dev/null)
printf 'def test_app():\n    assert True\n' > tests.py
git add tests.py </dev/null && c "Add tests"
printf 'tip %s\nbad %s\napp-blob %s\ntests-blob %s\n' "$(git rev-parse HEAD </dev/null)" "$bad" "$good" "$(git rev-parse HEAD:tests.py </dev/null)"
BUILD
)
out=$(su student -s /bin/sh -c "$script" </dev/null) || exit 1
for k in tip bad app-blob tests-blob; do
  v=$(printf '%s\n' "$out" | sed -n "s/^$k //p")
  case $v in
    ????????????????????????????????????????) ;;
    *) exit 1;;
  esac
  case $v in
    *[!0-9a-f]*) exit 1;;
  esac
  printf '%s\n' "$v" > "$S/$k" || exit 1
done
exit 0
