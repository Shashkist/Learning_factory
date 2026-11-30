#!/bin/sh
set -e
cd ~/project
git reset -q --soft HEAD~1
git commit -q -m 'Add login page'
