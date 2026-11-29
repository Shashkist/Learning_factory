# Solution

```bash
cat > ~/read_config.py <<'EOF'
import sys

try:
    with open(sys.argv[1]) as f:
        print(f.readline().rstrip("\n"))
except FileNotFoundError:
    print("missing config")
EOF
python3 read_config.py app.conf
python3 read_config.py missing.conf
```

`f.readline()` returns the first line including its newline, and `rstrip("\n")` removes that newline, because `print` adds its own. `open` raises `FileNotFoundError` when the file does not exist. The `except FileNotFoundError` block runs only for that error, prints the polite sentence, and the script ends normally with exit code 0.

Catching the one error you expect is the point. A different problem, such as a typo in the code, should still stop the script loudly instead of printing `missing config`.
