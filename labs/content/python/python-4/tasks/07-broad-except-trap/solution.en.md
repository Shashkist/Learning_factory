# Solution

```bash
cat > ~/stats.py <<'EOF'
import sys


def average(values):
    try:
        return sum(values) / len(values)
    except ZeroDivisionError:
        return "no numbers"


if __name__ == "__main__":
    print(average([float(a) for a in sys.argv[1:]]))
EOF
python3 stats.py 2 4 6
python3 stats.py
```

The trap: the starter used the name `totl` instead of `total`, a typo. Python raises `NameError` for a name that does not exist, but the starter wrapped the code in `except Exception:`, which catches almost every error, so the `NameError` was caught and the function returned `no numbers` for good input. There was no traceback and exit code 0, so the bug was invisible: the output looked like a valid answer.

Fixing the typo is only half of it. With `except Exception:` still there, the next typo, or `average(["a", "b"])`, which raises `TypeError`, would again turn into a quiet `no numbers`. The error that you really expect is `ZeroDivisionError`, from dividing by `len(values)` when the list is empty. Catch only that one: any other error then stops the program with a traceback that tells you what is wrong.

Testing for the empty list with `if not values:` before dividing works as well, and then no `except` is needed at all.
