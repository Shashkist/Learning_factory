#!/bin/sh
# Task 03: wip stuff is undone with its changes kept and recommitted as Add login page.
# The repository is the student's, so root never runs git on it: one reader runs as student (su),
# with every git call bounded by timeout, no fsmonitor, no hooks, no pager, no global or system
# config, no optional locks (the check writes nothing in the home folder), commit-graph, replace
# refs and grafts off (history is read from the real objects). The reader prints fixed flags; root
# prints PASS/FAIL with fixed hints.
cd / || exit 1
reader=$(cat <<'READER'
cd /home/student/project 2>/dev/null || { echo "nodir"; exit 0; }
export GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GIT_GRAFT_FILE=/dev/null
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
g() {
  timeout -k 1 5 /usr/bin/git -c core.commitGraph=false -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.pager=cat -c log.showSignature=false \
    -c core.attributesFile=/dev/null "$@" 2>/dev/null
}
top=$(g rev-parse --show-toplevel </dev/null)
[ "$top" = /home/student/project ] || { echo "norepo"; exit 0; }
anc() { [ -n "$1" ] && g merge-base --is-ancestor "$1" "$2" </dev/null; }
clean() { st=$(g status --porcelain --untracked-files=normal </dev/null) && [ -z "$st" ] && lv=$(g ls-files -v </dev/null) && ! printf '%s\n' "$lv" | grep -q '^[a-zS] '; }
onmain() { [ "$(g symbolic-ref -q HEAD </dev/null)" = refs/heads/main ]; }
onmain && [ "$(g log -n1 --format=%s refs/heads/main </dev/null)" = "Add login page" ] && echo subject
set -- $(g rev-list --parents -n1 refs/heads/main </dev/null)
[ $# -eq 2 ] && [ -n "$LF_PARENT" ] && [ "$2" = "$LF_PARENT" ] && echo parent
subs=$(g log --format=%s refs/heads/main </dev/null)
[ -n "$subs" ] && [ "$(g rev-list --count refs/heads/main </dev/null)" = 3 ] && ! printf '%s\n' "$subs" | grep -qx 'wip stuff' && echo history
tr=$(g rev-parse --verify --quiet 'refs/heads/main^{tree}' </dev/null)
[ -n "$tr" ] && [ "$tr" = "$LF_TREE" ] && echo tree
clean && echo clean
exit 0
READER
) || exit 1
rec() {
  v=$(cat "/var/lib/lf-git2/t03/$1" 2>/dev/null)
  case $v in
    ""|*[!0-9a-f]*) v=;;
  esac
  printf '%s' "$v"
}
facts=$(LF_PARENT=$(rec parent) LF_TREE=$(rec tree) timeout -k 1 20 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has subject && st=ok
item 1 $st "main must be checked out (git switch main) and its last commit must have exactly the message Add login page (capital A, no change); check with git log --oneline"
st=no; has parent && st=ok
item 2 $st "the last commit must sit directly on Add app.py: take wip stuff away (git reset --soft HEAD~1) before you commit again, instead of adding a commit on top of it"
st=no; has history && st=ok
item 3 $st "main must have exactly three commits and wip stuff must be gone from git log; undo that commit, do not keep it in the history"
st=no; has tree && st=ok
item 4 $st "the new commit must hold the old wip stuff content (login.py, nothing else). Undo wip stuff once with git reset --soft HEAD~1 and commit. If you ran --hard or went too far, press Restart task, or git reset --hard to the wip stuff hash from git reflog"
st=no; has clean && st=ok
item 5 $st "the working folder and the index must be clean: commit everything that git status shows, and leave no extra change"
exit $rc
