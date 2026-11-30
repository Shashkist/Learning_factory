#!/bin/sh
# Task 03: ~/config-commit.txt holds the short hash of the commit that added config.yml.
# The repository is the student's, so root never runs git on it: one reader runs as student (su),
# with every git call bounded by timeout, no fsmonitor, no hooks, no pager, no global or system
# config, and no optional locks (the check writes nothing in the home folder). The reader looks at
# the file type, reads at most 200 bytes, checks the token with a fixed pattern and resolves it to a
# full commit hash; it prints fixed flags and that hash. Root compares the hash with the record that
# setup kept where only root can read it, so a rewritten history cannot move the answer.
cd / || exit 1
reader=$(cat <<'READER'
f=/home/student/config-commit.txt
if [ -L "$f" ] || [ ! -f "$f" ] || [ ! -r "$f" ]; then echo nofile; exit 0; fi
echo file
raw=$(timeout -k 1 3 head -c 200 "$f" 2>/dev/null | tr -d '\000')
tok=$(printf '%s' "$raw" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
case $tok in
  *[!0-9a-f]*|"") exit 0;;
esac
n=${#tok}
[ "$n" -ge 7 ] && [ "$n" -le 40 ] || exit 0
echo token
cd /home/student/project 2>/dev/null || exit 0
export GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GIT_GRAFT_FILE=/dev/null
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
full=$(timeout -k 1 5 /usr/bin/git -c core.commitGraph=false -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.pager=cat \
  -c core.attributesFile=/dev/null rev-parse --verify --quiet "${tok}^{commit}" </dev/null 2>/dev/null)
case $full in
  *[!0-9a-f]*|"") exit 0;;
esac
echo "commit $full"
exit 0
READER
) || exit 1
facts=$(timeout -k 1 15 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
has() { printf '%s\n' "$facts" | grep -qx "$1"; }
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
st=no; has token && st=ok
if [ "$st" = ok ]; then echo "PASS 1"; else
  if has file; then
    echo "FAIL 1 ~/config-commit.txt must hold one hash and nothing else: 7 to 40 lowercase hex characters, no message, no second word; the short hash of git log --oneline is enough"
  else
    echo "FAIL 1 the file ~/config-commit.txt does not exist; write the short hash of the commit into it, for example with a redirect: command > ~/config-commit.txt"
  fi
  rc=1
fi
got=$(printf '%s\n' "$facts" | sed -n 's/^commit //p' | head -n 1)
st=no; [ -n "$got" ] && st=ok
item 2 $st "that text is not the hash of a commit in ~/project; copy the hash from the git log output (7 characters are enough) and check that it is from this repository"
want=$(cat /var/lib/lf-git1/config-commit 2>/dev/null)
st=no; [ -n "$want" ] && [ "$got" = "$want" ] && st=ok
item 3 $st "that commit did not add config.yml. Searching the messages only finds decoys; ask git log for the commits that Added a file (see the --diff-filter option) limited to the path config.yml"
exit $rc
