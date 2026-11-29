#!/bin/sh
set -e
cd ~/project
git log --diff-filter=A --format=%h -- config.yml > ~/config-commit.txt
