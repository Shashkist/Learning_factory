#!/bin/sh
set -e
cd ~/project
h=$(git reflog | awk '/commit: Add payment module/ {print $1; exit}')
git reset -q --hard "$h"
