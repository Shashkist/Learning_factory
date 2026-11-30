#!/bin/sh
set -e
cd ~/project
git switch -q -c feature
echo 'def login(): pass' > login.py
git add login.py
git commit -q -m 'Add login'
git switch -q main
git merge -q --no-edit feature
