#!/bin/sh
set -e
cd ~/project
git init -q -b main
git config user.name 'Lab Student'
git config user.email 'student@example.com'
git add README.md
git commit -q -m 'Add README'
