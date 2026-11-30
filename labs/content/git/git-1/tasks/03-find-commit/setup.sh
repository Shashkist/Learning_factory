#!/bin/sh
# Task 03 setup (runs as root; safe to run again). The lab's root cannot chown, so the repository is
# built by the student user. Author dates and file contents carry random numbers, so the commit
# hashes differ in every run. The full hash of the commit that added config.yml is kept in
# /var/lib/lf-git1, where only root can read, so rewriting the history cannot move the answer.
S=/var/lib/lf-git1
umask 077
mkdir -p "$S" || exit 1
chmod 0700 "$S"
rm -f -- "$S/config-commit"
script=$(cat <<'BUILD'
chmod u+rwx /home/student 2>/dev/null
cd /home/student || exit 1
for d in project .config/git .gitconfig config-commit.txt; do
  [ -e "$d" ] || [ -L "$d" ] || continue
  [ -L "$d" ] || chmod -R u+rwx -- "$d" 2>/dev/null
  rm -rf -- "$d"
done
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
umask 022
rnd() { od -An -N4 -tu4 /dev/urandom | tr -d ' \n'; }
t=$(( 1700000000 + $(rnd) % 9000000 ))
commit() {
  t=$(( t + 3600 + $(rnd) % 80000 ))
  GIT_AUTHOR_DATE="$t +0000" GIT_COMMITTER_DATE="$t +0000" git commit -q -m "$1" </dev/null
}
mkdir project && cd project || exit 1
git init -q -b main </dev/null || exit 1
git config user.name "Lab Student" || exit 1
git config user.email "student@example.com" || exit 1
printf '# Demo project\n' > README.md
git add README.md </dev/null && commit "Add README" || exit 1
printf 'PORT = %s\nprint("demo app")\n' "$(rnd)" > app.py
git add app.py </dev/null && commit "Add app.py" || exit 1
mkdir docs
printf 'Config layout notes %s\n- sections: server, limits\n' "$(rnd)" > docs/notes.md
git add docs/notes.md </dev/null && commit "Draft config.yml layout" || exit 1
printf 'server:\n  port: %s\nlimits:\n  timeout: %s\n' "$(rnd)" "$(rnd)" > config.yml
git add config.yml </dev/null && commit "Add service settings" || exit 1
adder=$(git rev-parse HEAD </dev/null) || exit 1
printf 'server:\n  port: %s\nlimits:\n  timeout: %s\n' "$(rnd)" "$(rnd)" > config.yml
git add config.yml </dev/null && commit "Update config.yml timeouts" || exit 1
mkdir tests
printf 'def test_demo():\n    assert %s > 0\n' "$(rnd)" > tests/test_app.py
git add tests/test_app.py </dev/null && commit "Add tests" || exit 1
printf '%s\n' "$adder"
BUILD
)
adder=$(su student -s /bin/sh -c "$script" </dev/null) || exit 1
case $adder in
  ????????????????????????????????????????) ;;
  *) exit 1;;
esac
printf '%s\n' "$adder" > "$S/config-commit" || exit 1
exit 0
