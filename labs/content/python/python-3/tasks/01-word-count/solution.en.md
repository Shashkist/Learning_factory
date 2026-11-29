# Solution

```bash
cat > ~/wordcount.py <<'EOF'
import sys

counts = {}
for word in open(sys.argv[1]).read().split():
    counts[word] = counts.get(word, 0) + 1

print(max(counts, key=counts.get))
EOF
python3 ~/wordcount.py ~/text.txt
```

`split()` with no argument cuts the text at every blank and newline, so it reads the whole file and ignores blank lines. The dict maps each word to how many times you saw it: `counts.get(word, 0)` is the current count, or `0` for a new word. `max(counts, key=counts.get)` goes over the keys and returns the one whose count is the highest.
