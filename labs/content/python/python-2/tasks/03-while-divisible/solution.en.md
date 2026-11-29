# Solution

```bash
cat > ~/divisible.py <<'EOF'
import sys

a = int(sys.argv[1])
b = int(sys.argv[2])
n = 1
while n % a != 0 or n % b != 0:
    n += 1
print(n)
EOF
python3 ~/divisible.py 7 5
python3 ~/divisible.py 4 6
```

The loop keeps going while the candidate fails at least one of the two tests, so the condition joins the failures with `or`: stop only when `n` is divisible by `a` and by `b`. Starting at `1` (not `0`, which every number divides) makes the first hit the smallest positive one. The arguments are strings, so `int()` comes first.
