#!/bin/sh
set -e
cd ~/project
git merge feature >/dev/null 2>&1 || true
printf 'title: Team notes\n%s\n%s\nfooter: end\n' "$(git show main:notes.txt | grep '^status:')" "$(git show feature:notes.txt | grep '^status:')" > notes.txt
git add notes.txt
git commit -q --no-edit
