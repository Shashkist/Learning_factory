#!/bin/sh
# Task 05: work stashed and popped, the typo fixed on hotfix with the commit Fix typo.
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
hf=refs/heads/hotfix
if [ -n "$LF_HOTFIX_TIP" ] && anc "$LF_HOTFIX_TIP" "$hf" && g log --format=%s "$LF_HOTFIX_TIP..$hf" </dev/null | grep -qx 'Fix typo'; then echo fixcommit; fi
rd=$(g cat-file blob "$hf:README.md" </dev/null | head -c 20000)
if printf '%s\n' "$rd" | grep -qx 'Hello from the demo' && ! printf '%s\n' "$rd" | grep -q 'Helo'; then echo readme; fi
onmain && [ -n "$LF_MAIN_TIP" ] && [ "$(g rev-parse --verify --quiet refs/heads/main </dev/null)" = "$LF_MAIN_TIP" ] && echo mainback
if [ -n "$LF_TODO_BLOB" ] && [ -f todo.txt ] && [ ! -L todo.txt ] && [ "$(g hash-object --no-filters todo.txt </dev/null)" = "$LF_TODO_BLOB" ]; then echo todo; fi
if ! g rev-parse --verify --quiet refs/stash </dev/null >/dev/null && [ ! -s .git/logs/refs/stash ]; then echo nostash; fi
exit 0
READER
) || exit 1
rec() {
  v=$(cat "/var/lib/lf-git2/t05/$1" 2>/dev/null)
  case $v in
    ""|*[!0-9a-f]*) v=;;
  esac
  printf '%s' "$v"
}
facts=$(LF_MAIN_TIP=$(rec main-tip) LF_HOTFIX_TIP=$(rec hotfix-tip) LF_TODO_BLOB=$(rec todo-blob) timeout -k 1 20 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has fixcommit && st=ok
item 1 $st "the branch hotfix has no new commit with the message Fix typo on top of its old history; stash your work, git switch hotfix, fix the typo, then git commit with that message"
st=no; has readme && st=ok
item 2 $st "README.md on hotfix must have the line Hello from the demo and no Helo; fix the typo in README.md while hotfix is checked out and commit it"
st=no; has mainback && st=ok
item 3 $st "you must end on main and main must be unchanged (no new commit on it); go back with git switch main"
st=no; has todo && st=ok
item 4 $st "todo.txt on main must have your unsaved third line again, exactly as it was; get it back with git stash pop (it must not be lost, committed or changed)"
st=no; has nostash && st=ok
item 5 $st "the stash list must be empty; git stash list shows what is left, and git stash pop brings the work back and removes the stash entry"
exit $rc
