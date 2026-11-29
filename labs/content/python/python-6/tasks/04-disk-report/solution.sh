#!/bin/sh
cat > ~/disk_report.py <<'EOS'
import os
import sys

root = sys.argv[1]
files = []
for folder, subfolders, names in os.walk(root):
    for name in names:
        path = os.path.join(folder, name)
        files.append((os.path.getsize(path), os.path.relpath(path, root)))
files.sort(reverse=True)
for size, path in files[:5]:
    print(size, path)
EOS
cd ~ && python3 disk_report.py data
