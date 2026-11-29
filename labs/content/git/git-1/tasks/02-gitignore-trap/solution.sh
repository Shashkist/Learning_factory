#!/bin/sh
set -e
cd ~/project
echo '*.log' > .gitignore
git rm -q --cached app.log
git add .gitignore
git commit -q -m 'Ignore log files'
