#!/bin/sh
cat > ~/cleanup.py <<'EOS'
import os
import sys
import time

args = sys.argv[1:]
dry_run = "--dry-run" in args
days = int(args[args.index("--days") + 1])
folder = args[-1]
limit = time.time() - days * 86400
for base, subfolders, names in os.walk(folder):
    for name in names:
        path = os.path.join(base, name)
        if os.path.getmtime(path) < limit:
            if dry_run:
                print("would delete", path)
            else:
                os.remove(path)
EOS
cd ~ && python3 cleanup.py --days 7 --dry-run scratch && python3 cleanup.py --days 7 scratch
