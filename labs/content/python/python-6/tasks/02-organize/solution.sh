#!/bin/sh
cat > ~/organize.py <<'EOS'
import os
import sys

folder = sys.argv[1]
for name in os.listdir(folder):
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        continue
    if "." in name:
        ext = name.rsplit(".", 1)[1]
    else:
        ext = "other"
    os.makedirs(os.path.join(folder, ext), exist_ok=True)
    os.rename(path, os.path.join(folder, ext, name))
EOS
cd ~ && python3 organize.py downloads
