#!/bin/sh
# Task 06: the commit Add search is on feature and main is back at Add app.py.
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
found=$(g log --max-count=300 --format='%H %s' refs/heads/feature </dev/null | while IFS= read -r line; do
  h=${line%% *}
  s=${line#* }
  [ "$s" = "Add search" ] || continue
  [ -n "$LF_SEARCH_BLOB" ] && [ "$(g rev-parse --verify --quiet "$h:search.py" </dev/null)" = "$LF_SEARCH_BLOB" ] || continue
  g diff-tree -r --root --no-commit-id --name-only --diff-filter=A --no-ext-diff "$h" </dev/null | grep -qx search.py || continue
  echo found
  break
done)
[ "$found" = found ] && echo on_feature
anc "$LF_APP_TIP" refs/heads/feature && echo feature_base
[ -n "$LF_APP_TIP" ] && [ "$(g rev-parse --verify --quiet refs/heads/main </dev/null)" = "$LF_APP_TIP" ] && echo main_back
clean && echo clean
exit 0
READER
) || exit 1
rec() {
  v=$(cat "/var/lib/lf-git2/t06/$1" 2>/dev/null)
  case $v in
    ""|*[!0-9a-f]*) v=;;
  esac
  printf '%s' "$v"
}
facts=$(LF_APP_TIP=$(rec app-tip) LF_SEARCH_BLOB=$(rec search-blob) timeout -k 1 20 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has on_feature && st=ok
item 1 $st "feature has no commit Add search with the original search.py; that commit was made on main by mistake and belongs on feature. Compare git log on both branches (git reflog if it vanished)"
st=no; has feature_base && st=ok
item 2 $st "feature must still start with Add README and Add app.py; do not rebuild it, bring the Add search commit onto it"
st=no; has main_back && st=ok
item 3 $st "the last commit of main must be Add app.py again, without Add search. Check with git log --oneline main and git log --oneline feature"
st=no; has clean && st=ok
item 4 $st "the working folder and the index must be clean: no staged, changed or untracked files such as search.py left over; check git status"
exit $rc
