# Solution

```bash
cat > ~/merge.py <<'EOF'
import sys


def parse(text):
    return dict(pair.split("=", 1) for pair in text.split(",") if pair)


merged = {**parse(sys.argv[1]), **parse(sys.argv[2])}
print(",".join(f"{key}={value}" for key, value in merged.items()))
EOF
python3 ~/merge.py a=1,b=2 b=3,c=4
```

`parse()` turns `a=1,b=2` into `{"a": "1", "b": "2"}`: it splits at the commas, then every pair at the first `=`. `{**a, **b}` copies the items of `a` and then the items of `b`, so on a shared key the later value replaces the earlier one, while the key keeps its first position. That gives the order of the keys of `a` first and the new keys of `b` after them. `a | b` and `a.update(b)` do the same job.
