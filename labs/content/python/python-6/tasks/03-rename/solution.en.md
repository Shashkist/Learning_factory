# Solution

```bash
cat > ~/rename.py <<'EOF'
import os
import sys
import time

folder = sys.argv[1]
for name in os.listdir(folder):
    path = os.path.join(folder, name)
    if os.path.isfile(path) and name.endswith(".txt"):
        day = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(path)))
        os.rename(path, os.path.join(folder, day + "_" + name))
EOF
python3 rename.py documents
ls documents
```

`os.listdir` lists only the names directly inside the folder, so sub-folders are never entered. `os.path.isfile` keeps out a folder that happens to be named like `archive.txt`, and `endswith(".txt")` keeps out `notes.txt.bak` and `data.csv`. The date comes from the file's modification time, not from today: `os.path.getmtime` gives seconds, `time.localtime` turns them into a date, and `time.strftime` writes it as `2024-03-05`. The new path is built in the same folder with `os.path.join`, so `os.rename` renames the file in place and the content stays.
