#!/bin/sh
# Task 04: main is back at the lost commit Add payment module.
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
onmain && echo on_main
[ -n "$LF_LOST" ] && [ "$(g cat-file -t "$LF_LOST" </dev/null)" = commit ] && anc "$LF_LOST" refs/heads/main && echo has_lost
[ -n "$(g ls-tree --name-only refs/heads/main pay.py </dev/null)" ] && echo main_tree
want=$(g rev-parse --verify --quiet "$LF_LOST:pay.py" </dev/null)
if [ -n "$want" ] && [ -f pay.py ] && [ ! -L pay.py ] && [ "$(g hash-object --no-filters pay.py </dev/null)" = "$want" ]; then echo file_ok; fi
clean && echo clean
exit 0
READER
) || exit 1
rec() {
  v=$(cat "/var/lib/lf-git2/t04/$1" 2>/dev/null)
  case $v in
    ""|*[!0-9a-f]*) v=;;
  esac
  printf '%s' "$v"
}
facts=$(LF_LOST=$(rec lost) timeout -k 1 20 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has on_main && st=ok
item 1 $st "the branch main must be checked out; run git switch main (a detached HEAD is not main)"
st=no; has has_lost && st=ok
item 2 $st "main must hold the original commit Add payment module, the hash that git reflog shows; a cherry-pick makes a copy with a new hash and does not count. With main checked out run git reset --hard HASH"
st=no; has main_tree && st=ok
item 3 $st "main has no pay.py; the lost commit Add payment module added it, so main must point at that commit again (git reflog shows it)"
st=no; has file_ok && st=ok
item 4 $st "pay.py in the working folder is missing or is not the version of the Add payment module commit; bring main to that commit and do not edit the file"
st=no; has clean && st=ok
item 5 $st "the working folder must be clean: no changed, staged or untracked files; check git status"
exit $rc
