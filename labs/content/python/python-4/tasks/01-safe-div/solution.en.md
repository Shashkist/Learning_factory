# Solution

```bash
cat > ~/safe_div.py <<'EOF'
import sys

a = int(sys.argv[1])
b = int(sys.argv[2])
try:
    print(a / b)
except ZeroDivisionError:
    print("cannot divide by zero")
EOF
python3 safe_div.py 10 2
python3 safe_div.py 5 0
```

`/` is a true division, so `10 / 2` is `5.0`, a float. When `b` is 0 the division raises `ZeroDivisionError`. Without the `try` the script would stop with a traceback and exit code 1. With `except ZeroDivisionError` only that one error is handled: the script prints its own sentence and ends normally with exit code 0.

An `if b == 0:` before the division works too. The `try` and `except` way is the one to learn here, because it is how you deal with errors that you cannot easily check for in advance.
