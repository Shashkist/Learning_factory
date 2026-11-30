#!/bin/sh
set -e
cd ~/project
git diff -U0 -- settings.conf | grep '^+[^+]' | cut -c2- > ~/changed-line.txt
