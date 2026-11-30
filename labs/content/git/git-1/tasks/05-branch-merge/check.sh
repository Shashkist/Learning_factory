#!/bin/sh
# Task 05: branch feature has the commit "Add login" (adds login.py) and main contains it.
# The repository is the student's, so root never runs git on it: one reader runs as student (su),
# with every git call bounded by timeout, no fsmonitor, no hooks, no pager, no global or system
# config, and no optional locks (the check writes nothing in the home folder). Reachability is
# read from the commit lists of the two branches (the history, not a ref written by hand: a ref to a
# missing commit lists nothing). The reader prints fixed flags; root prints PASS/FAIL with fixed hints.
cd / || exit 1
reader=$(cat <<'READER'
cd /home/student/project 2>/dev/null || { echo "nodir"; exit 0; }
export GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GIT_GRAFT_FILE=/dev/null
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
g() {
  timeout -k 1 5 /usr/bin/git -c core.commitGraph=false -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.pager=cat \
    -c core.attributesFile=/dev/null "$@" 2>/dev/null
}
top=$(g rev-parse --show-toplevel </dev/null)
[ "$top" = /home/student/project ] || { echo "norepo"; exit 0; }
g rev-parse --verify --quiet 'refs/heads/feature^{commit}' </dev/null >/dev/null && echo branch
# walk branch: prints "login" when a commit "Add login" that adds login.py is in its history
walk() {
  g log --max-count=300 --format='%H %s' "refs/heads/$1" </dev/null | while IFS= read -r line; do
    h=${line%% *}
    s=${line#* }
    [ "$s" = "Add login" ] || continue
    g diff-tree -r --root --no-commit-id --name-only --diff-filter=A --no-ext-diff "$h" </dev/null | grep -qx login.py || continue
    echo login
    break
  done
}
[ "$(walk feature)" = login ] && echo on_feature
[ "$(walk main)" = login ] && echo on_main
[ -n "$(g ls-tree --name-only refs/heads/main login.py </dev/null)" ] && echo main_tree
[ -n "$LF_TIP" ] && g merge-base --is-ancestor "$LF_TIP" refs/heads/main </dev/null && echo main_base
exit 0
READER
) || exit 1
tip=$(cat /var/lib/lf-git1/setup-tip 2>/dev/null)
case $tip in
  *[!0-9a-f]*) tip=;;
esac
facts=$(LF_TIP=$tip timeout -k 1 20 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has branch && st=ok
item 1 $st "there is no branch named feature (lowercase, exactly); create it and switch to it with git switch -c feature, and check with git branch"
st=no; has on_feature && st=ok
item 2 $st "no commit with the message Add login that adds login.py is on feature; on that branch create login.py, stage it with git add and commit with exactly that message"
st=no; has on_main && st=ok
item 3 $st "the Add login commit is not on main yet; switch back to main with git switch main and merge the work in with git merge feature, then look at git log on main"
st=no; has main_tree && has main_base && st=ok
item 4 $st "main must have login.py and still have its first two commits (Add README, Add app.py); merge feature into main, do not rebuild main from scratch"
exit $rc
