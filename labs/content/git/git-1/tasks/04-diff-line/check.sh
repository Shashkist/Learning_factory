#!/bin/sh
# Task 04: ~/changed-line.txt holds the new line of the uncommitted change in settings.conf.
# The repository is the student's, so root never runs git on it: one reader runs as student (su),
# with every git call bounded by timeout, no fsmonitor, no hooks, no pager, no global or system
# config, and no optional locks (the check writes nothing in the home folder). The reader only
# copies the answer file (a regular file, at most 300 bytes, as base64) and prints sha256 sums of the
# working copy of settings.conf and of the committed one, with no filters and no diff. Root decides
# from the record that setup kept where only root can read it.
cd / || exit 1
reader=$(cat <<'READER'
f=/home/student/changed-line.txt
if [ -f "$f" ] && [ ! -L "$f" ] && [ -r "$f" ]; then
  echo "A $(timeout -k 1 3 head -c 300 "$f" 2>/dev/null | tr -d '\000' | base64 -w0)"
else
  echo noanswer
fi
cd /home/student/project 2>/dev/null || exit 0
export GIT_OPTIONAL_LOCKS=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GIT_GRAFT_FILE=/dev/null
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
if [ -f settings.conf ] && [ ! -L settings.conf ]; then
  echo "W $(timeout -k 1 3 sha256sum < settings.conf 2>/dev/null | cut -d' ' -f1)"
fi
echo "C $(timeout -k 1 5 /usr/bin/git -c core.commitGraph=false -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.pager=cat \
  -c core.attributesFile=/dev/null cat-file blob HEAD:settings.conf </dev/null 2>/dev/null | sha256sum | cut -d' ' -f1)"
exit 0
READER
) || exit 1
facts=$(timeout -k 1 15 su student -s /bin/sh -c "$reader" </dev/null 2>/dev/null)
R=/var/lib/lf-git1/diff-record
newl=$(sed -n 's/^NEW //p' "$R" 2>/dev/null | head -n 1)
oldl=$(sed -n 's/^OLD //p' "$R" 2>/dev/null | head -n 1)
h0=$(sed -n 's/^H0 //p' "$R" 2>/dev/null | head -n 1)
h1=$(sed -n 's/^H1 //p' "$R" 2>/dev/null | head -n 1)
rc=0
item() {
  if [ "$2" = ok ]; then echo "PASS $1"; else echo "FAIL $1 $3"; rc=1; fi
}
b64=$(printf '%s\n' "$facts" | sed -n 's/^A //p' | head -n 1)
if [ -z "$b64" ] && ! printf '%s\n' "$facts" | grep -qx 'A '; then
  have=no
else
  have=ok
fi
item 1 $have "the file ~/changed-line.txt does not exist; write the line into it with a redirect: command > ~/changed-line.txt"
ans=$(printf '%s' "$b64" | base64 -d 2>/dev/null | tr -d '\000')
ans=${ans#"${ans%%[![:space:]]*}"}
ans=${ans%"${ans##*[![:space:]]}"}
if [ "$have" != ok ]; then
  echo "FAIL 2 create ~/changed-line.txt first, then it must hold the new line of the change"
  rc=1
elif [ -n "$newl" ] && [ "$ans" = "$newl" ]; then
  echo "PASS 2"
elif [ -n "$oldl" ] && [ "$ans" = "$oldl" ]; then
  echo "FAIL 2 that is the old line, the one that starts with - in git diff; write the new line, the one that starts with +, without the + sign"
  rc=1
else
  echo "FAIL 2 ~/changed-line.txt must hold exactly one line: the line that starts with + in git diff, without the + sign. Run git diff in ~/project and copy only that line"
  rc=1
fi
w=$(printf '%s\n' "$facts" | sed -n 's/^W //p' | head -n 1)
c=$(printf '%s\n' "$facts" | sed -n 's/^C //p' | head -n 1)
st=no
[ -n "$h0" ] && [ -n "$h1" ] && [ "$w" = "$h1" ] && [ "$c" = "$h0" ] && st=ok
item 3 $st "settings.conf must keep its uncommitted change: do not commit it and do not undo it. Only read it with git diff. If you lost it, use Restart task"
exit $rc
