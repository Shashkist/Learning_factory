# Solution

```bash
cat > ~/countdown.py <<'EOF'
import sys

n = int(sys.argv[1])
for i in range(n, 0, -1):
    print(i)
print("Liftoff!")
EOF
python3 ~/countdown.py 10
```

The trap: the natural-looking `range(N, 1, -1)` stops at 2 and never prints the 1, because the stop value of `range` is not included. It is an off-by-one error: the last number you want is `1`, so the stop value must be one step past it, which is `0`. That gives `range(N, 0, -1)`. Going too far the other way, `range(N, -1, -1)`, prints a `0` that does not belong. Always run the script and look at the last number it prints.
