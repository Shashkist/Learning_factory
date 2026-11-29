# Solution

```bash
cat > ~/scores.py <<'EOF'
import sys

pairs = []
for arg in sys.argv[1:]:
    name, score = arg.split(":")
    pairs.append((name, int(score)))

pairs.sort(key=lambda pair: pair[1], reverse=True)
for name, score in pairs:
    print(name, score)
EOF
python3 ~/scores.py dana:70 omer:95 noa:80
```

Each pair is a tuple `(name, score)`. `key=lambda pair: pair[1]` tells `sort` to compare the second item of each tuple, the score, and `reverse=True` puts the highest first. The `int(...)` matters: as text `"9"` is bigger than `"100"`, because text is compared letter by letter. `print(name, score)` puts a single space between its arguments.
