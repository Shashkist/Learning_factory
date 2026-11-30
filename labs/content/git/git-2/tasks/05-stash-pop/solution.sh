#!/bin/sh
set -e
cd ~/project
git stash -q
git switch -q hotfix
sed -i 's/Helo/Hello/' README.md
git commit -q -am 'Fix typo'
git switch -q main
git stash pop -q
