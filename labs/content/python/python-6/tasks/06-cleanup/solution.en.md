# Solution

```bash
cat > ~/cleanup.py <<'EOF'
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
EOF
python3 cleanup.py --days 7 --dry-run scratch
python3 cleanup.py --days 7 scratch
ls -R scratch
```

The number comes right after `--days`, so `args.index("--days") + 1` finds it wherever the flag stands, and the folder is always the last argument. A file is old when its modification time is smaller than `limit`, the moment 7 days (7 times 86400 seconds) before now, so a file a little younger stays and a file a little older goes. `os.walk` yields only files in `names`, so folders are never removed, and a name with no extension is treated like any other. With `--dry-run` the script only prints, and `os.remove` is never reached: always run the dry run first.
