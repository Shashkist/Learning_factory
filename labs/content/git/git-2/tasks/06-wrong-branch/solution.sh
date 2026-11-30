#!/bin/sh
set -e
cd ~/project
git switch -q feature
git merge -q --ff-only main
git switch -q main
git reset -q --hard HEAD~1
