#!/bin/sh
# Task 02: the bad commit Enable debug mode is reverted by a new commit, history kept.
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
onmain && h=$(g rev-parse --verify --quiet 'HEAD^{commit}' </dev/null) && [ -n "$LF_TIP" ] && [ "$h" != "$LF_TIP" ] && anc "$LF_TIP" HEAD && echo grew
anc "$LF_BAD" HEAD && echo badkept
a=$(g rev-parse --verify --quiet HEAD:app.py </dev/null)
[ -n "$a" ] && [ "$a" = "$LF_APP_BLOB" ] && echo appback
t=$(g rev-parse --verify --quiet HEAD:tests.py </dev/null)
[ -n "$t" ] && [ "$t" = "$LF_TESTS_BLOB" ] && echo testskept
clean && echo clean
exit 0
READER
) || exit 1
rec() {
  v=$(cat "/var/lib/lf-git2/t02/$1" 2>/dev/null)
  case $v in
    ""|*[!0-9a-f]*) v=;;
  esac
  printf '%s' "$v"
}
facts=$(LF_TIP=$(rec tip) LF_BAD=$(rec bad) LF_APP_BLOB=$(rec app-blob) LF_TESTS_BLOB=$(rec tests-blob) timeout -k 1 20 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has grew && st=ok
item 1 $st "the history did not grow: on main there must be a new commit on top of the old four, nothing rewritten; undo the bad commit with git revert and its hash from git log --oneline"
st=no; has badkept && st=ok
item 2 $st "the commit Enable debug mode must stay in the history of main; undo it with a new commit (git revert), do not erase it and do not rebuild the history"
st=no; has appback && st=ok
item 3 $st "app.py is not the same as before the commit Enable debug mode; the line DEBUG = False must be back and nothing else changed (git revert of that commit does exactly this)"
st=no; has testskept && st=ok
item 4 $st "tests.py (added after the bad commit) must still be in main, unchanged; revert only Enable debug mode, not Add tests"
st=no; has clean && st=ok
item 5 $st "the working folder must be clean: no unfinished revert, no staged or edited files; finish with git commit, or look at git status"
exit $rc
