#!/bin/sh
# Task 02: .gitignore for *.log, and app.log (staged at the start) untracked and committed away.
# The repository is the student's, so root never runs git on it: one reader runs as student (su),
# with every git call bounded by timeout, no fsmonitor, no hooks, no pager, no global, system or
# core excludes, and no optional locks (the check writes nothing in the home folder). Ignore rules
# are looked at with --no-index, so they count even for a file that is already tracked, and only
# rules from ~/project/.gitignore count. The reader prints fixed flags (and the sha256 of app.log);
# root compares the sha256 with the record that setup kept and prints PASS/FAIL with fixed hints.
cd / || exit 1
reader=$(cat <<'READER'
cd /home/student/project 2>/dev/null || { echo "nodir"; exit 0; }
export GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GIT_GRAFT_FILE=/dev/null
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
g() {
  timeout -k 1 5 /usr/bin/git -c core.commitGraph=false -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.pager=cat \
    -c core.attributesFile=/dev/null -c core.excludesFile=/dev/null "$@" 2>/dev/null
}
top=$(g rev-parse --show-toplevel </dev/null)
[ "$top" = /home/student/project ] || { echo "norepo"; exit 0; }
g rev-parse --verify --quiet 'HEAD^{commit}' </dev/null >/dev/null && echo head
ign() {
  g check-ignore -q --no-index -- "$1" </dev/null || return 1
  o=$(g check-ignore -v --no-index -- "$1" </dev/null)
  rc=$?
  [ "$rc" = 0 ] || return 1
  case $o in .gitignore:*) return 0;; esac
  return 1
}
ign app.log && echo ign_app
if ign debug.log; then
  g check-ignore -q --no-index -- README.md </dev/null
  [ $? = 1 ] && echo ign_wide
fi
if [ -z "$(g ls-files -- app.log </dev/null)" ] && [ -z "$(g ls-tree --name-only HEAD -- app.log </dev/null)" ]; then
  g rev-parse --verify --quiet 'HEAD^{commit}' </dev/null >/dev/null && echo untracked
fi
if [ -f app.log ] && [ ! -L app.log ]; then
  s=$(timeout -k 1 5 sha256sum < app.log 2>/dev/null | cut -d' ' -f1)
  echo "sha $s"
fi
[ "$(g log -1 --format=%s HEAD </dev/null)" = "Ignore log files" ] && echo subject
[ -n "$(g ls-tree --name-only HEAD .gitignore </dev/null)" ] && echo has_ignore
exit 0
READER
) || exit 1
facts=$(timeout -k 1 15 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has ign_app && st=ok
item 1 $st "Git does not ignore app.log because of ~/project/.gitignore; create that file with a rule that matches log files, for example one line with a wildcard pattern"
st=no; has ign_wide && st=ok
item 2 $st "the rule in .gitignore must match every .log file, not only app.log, and must not match README.md; use a wildcard pattern for the file ending, not a whole name"
st=no; has untracked && st=ok
item 3 $st "app.log is still tracked by Git: it was staged, so it is in the index, and a .gitignore rule does not affect a file Git already tracks. Take it out of the index only (keep the file on disk), then commit; see git help rm"
want=$(cat /var/lib/lf-git1/app-log.sha 2>/dev/null)
st=no
[ -n "$want" ] && has "sha $want" && st=ok
item 4 $st "app.log must stay in ~/project with the content it had; do not delete or edit it. If it is gone, use Restart task"
st=no; has subject && st=ok
item 5 $st "the last commit must have the message Ignore log files exactly; make a commit with git commit -m, or fix the last one with git commit --amend -m"
st=no; has has_ignore && st=ok
item 6 $st "the last commit must contain .gitignore; stage it with git add .gitignore and commit"
exit $rc
