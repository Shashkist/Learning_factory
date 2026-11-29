# Solution

```bash
cat > ~/common.py <<'EOF'
import sys


def names(path):
    return {line.strip() for line in open(path) if line.strip()}


for name in sorted(names(sys.argv[1]) & names(sys.argv[2])):
    print(name)
EOF
python3 ~/common.py ~/a.txt ~/b.txt
```

`names()` builds a set from a file: each line is stripped, and an empty line is skipped. A set holds every value once, so a repeated name is stored once. The `&` operator is the intersection of two sets, the values that are in both. A set has no order, so `sorted(...)` puts the names in alphabetical order before they are printed.
