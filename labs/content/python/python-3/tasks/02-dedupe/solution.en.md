# Solution

```bash
cat > ~/dedupe.py <<'EOF'
import sys

seen = set()
result = []
for word in sys.argv[1:]:
    if word not in seen:
        seen.add(word)
        result.append(word)

print(" ".join(result))
EOF
python3 ~/dedupe.py pear apple pear fig apple
```

A `set` has no order, so it only remembers which words were already seen, and the list `result` keeps the order. Checking `word not in seen` is fast even for long lists. A shorter way is `" ".join(dict.fromkeys(sys.argv[1:]))`: a dict keeps the order in which the keys were added, and a repeated key is stored once.
