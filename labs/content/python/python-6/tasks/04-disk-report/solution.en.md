# Solution

```bash
cat > ~/disk_report.py <<'EOF'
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
EOF
python3 disk_report.py data
```

`os.walk` visits every level, and `names` holds only files, so folders are never listed. Each file becomes a `(size, path)` pair with the size first, so `sort(reverse=True)` orders the pairs from the biggest size down. `[:5]` keeps five pairs, and `print(size, path)` separates the two values with a space. `os.path.relpath` cuts the folder name off the front, so the path is relative to the folder you were given.
