#!/bin/sh
set -e
cd ~/project
git revert --no-edit "$(git log --format=%h --grep='^Enable debug mode$' -n1)" >/dev/null
