# Solution

```bash
cat > ~/organize.py <<'EOF'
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
EOF
python3 organize.py downloads
ls downloads
```

`os.listdir` returns names only, so `os.path.join` builds the full path, and `os.path.isfile` skips the folders that are already there. The extension is the text after the LAST dot, so `rsplit(".", 1)` splits only once, from the right: `backup.tar.gz` gives `gz`. The trap is the file with no extension, such as `todo`: it has no dot, so `name.split(".")[1]` raises an `IndexError`, and a script that only handles names with a dot crashes or leaves that file behind. Check for the dot first and use the folder `other` as the fallback. `os.path.splitext(name)[1]` also works, but it keeps the dot and gives an empty text for a name with no dot, so remove the dot and fall back to `other`.
