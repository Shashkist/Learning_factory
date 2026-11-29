#!/bin/sh
cat > ~/rename.py <<'EOS'
import os
import sys
import time

folder = sys.argv[1]
for name in os.listdir(folder):
    path = os.path.join(folder, name)
    if os.path.isfile(path) and name.endswith(".txt"):
        day = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(path)))
        os.rename(path, os.path.join(folder, day + "_" + name))
EOS
cd ~ && python3 rename.py documents
