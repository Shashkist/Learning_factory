#!/bin/sh
# Task 01: ~/project is a repository with a local identity and an "Add README" commit.
# The repository is the student's, so root never runs git on it: one reader runs as student (su),
# with every git call bounded by timeout, no fsmonitor, no hooks, no pager, no global or system
# config, and no optional locks (so the check writes nothing in the home folder). The reader
# prints fixed flags only; root turns them into PASS/FAIL lines with fixed hints.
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
[ "$top" = /home/student/project ] && echo repo
v=$(g config --local --get user.name </dev/null)
[ "$v" = "Lab Student" ] && echo name
v=$(g config --local --get user.email </dev/null)
[ "$v" = "student@example.com" ] && echo email
g log --max-count=300 --format='%H %s' HEAD </dev/null | while IFS= read -r line; do
  h=${line%% *}
  s=${line#* }
  [ "$s" = "Add README" ] || continue
  echo msg
  [ -n "$(g ls-tree --name-only "$h" README.md </dev/null)" ] || continue
  echo tree
  an=$(g log -1 --format=%an "$h" </dev/null)
  ae=$(g log -1 --format=%ae "$h" </dev/null)
  [ "$an" = "Lab Student" ] && [ "$ae" = "student@example.com" ] && echo author
done
exit 0
READER
) || exit 1
facts=$(timeout -k 1 15 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has repo && st=ok
item 1 $st "~/project is not a Git repository yet; go into it with cd ~/project and create one with git init"
st=no; has name && st=ok
item 2 $st "user.name is not Lab Student in this repository's own config (a global value does not count); set it with git config user.name \"Lab Student\" inside ~/project"
st=no; has email && st=ok
item 3 $st "user.email is not student@example.com in this repository's own config (a global value does not count); set it with git config user.email inside ~/project"
st=no; has msg && st=ok
item 4 $st "no commit with the message Add README yet; add the file with git add, then git commit -m with exactly that message, and look at git log to see it"
st=no; has tree && st=ok
item 5 $st "the commit with the message Add README does not contain README.md; stage the file with git add README.md before you commit"
st=no; has author && st=ok
item 6 $st "the author of that commit is not Lab Student <student@example.com>; set the identity in the repository's config first, then make the commit"
exit $rc
