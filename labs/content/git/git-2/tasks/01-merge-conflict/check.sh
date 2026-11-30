#!/bin/sh
# Task 01: main is a merge of main and feature, with both status lines kept.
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
onmain && [ ! -e .git/MERGE_HEAD ] && echo on_main
set -- $(g rev-list --parents -n1 refs/heads/main </dev/null)
[ $# -eq 3 ] && [ -n "$LF_MAIN_TIP" ] && [ -n "$LF_FEATURE_TIP" ] && { { [ "$2" = "$LF_MAIN_TIP" ] && [ "$3" = "$LF_FEATURE_TIP" ]; } || { [ "$2" = "$LF_FEATURE_TIP" ] && [ "$3" = "$LF_MAIN_TIP" ]; }; } && echo merge
notes=$(g cat-file blob refs/heads/main:notes.txt </dev/null | head -c 20000)
if [ -n "$notes" ] && ! printf '%s\n' "$notes" | grep -Eq '^(<<<<<<<|=======|>>>>>>>)'; then echo nomarkers; fi
ms=$(g cat-file blob "$LF_MAIN_TIP:notes.txt" </dev/null | grep '^status:')
fs=$(g cat-file blob "$LF_FEATURE_TIP:notes.txt" </dev/null | grep '^status:')
if [ -n "$notes" ] && [ -n "$ms" ] && [ -n "$fs" ] && [ "$ms" != "$fs" ] \
  && [ "$(printf '%s\n' "$notes" | grep -cxF -- "$ms")" = 1 ] && [ "$(printf '%s\n' "$notes" | grep -cxF -- "$fs")" = 1 ]; then echo both; fi
if [ "$(printf '%s\n' "$notes" | grep -cxF 'title: Team notes')" = 1 ] && [ "$(printf '%s\n' "$notes" | grep -cxF 'footer: end')" = 1 ]; then echo titlefooter; fi
exit 0
READER
) || exit 1
rec() {
  v=$(cat "/var/lib/lf-git2/t01/$1" 2>/dev/null)
  case $v in
    ""|*[!0-9a-f]*) v=;;
  esac
  printf '%s' "$v"
}
facts=$(LF_MAIN_TIP=$(rec main-tip) LF_FEATURE_TIP=$(rec feature-tip) timeout -k 1 20 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has on_main && st=ok
item 1 $st "main must be checked out and no merge may be waiting to be finished; run git status, and if a merge is still open finish it with git add notes.txt and git commit"
st=no; has merge && st=ok
item 2 $st "the last commit of main is not the merge of feature into main; on main run git merge feature, fix notes.txt, git add notes.txt and git commit. One normal commit with both lines is not a merge"
st=no; has nomarkers && st=ok
item 3 $st "notes.txt in the last commit of main has conflict markers (lines that start with <<<<<<<, ======= or >>>>>>>) or is missing; edit the file, delete the markers, then git add and git commit"
st=no; has both && st=ok
item 4 $st "notes.txt must hold both status lines, the one from main and the one from feature, each exactly once; keep both lines (see git show main:notes.txt and git show feature:notes.txt)"
st=no; has titlefooter && st=ok
item 5 $st "the title: Team notes line and the footer: end line must each stay exactly once in notes.txt; do not delete or repeat them while you edit"
exit $rc
