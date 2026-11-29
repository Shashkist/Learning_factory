# Solution

```bash
cat > ~/utils.py <<'EOF'
def is_even(n):
    return n % 2 == 0


def factorial(n):
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result


def count_vowels(s):
    count = 0
    for ch in s.lower():
        if ch in "aeiou":
            count += 1
    return count
EOF
cd ~ && python3 -c "import utils; print(utils.is_even(4), utils.factorial(5), utils.count_vowels('hello'))"
```

`n % 2 == 0` is already `True` or `False`, so it can be returned as it is. In `factorial` the product starts at `1`, so `factorial(0)` and `factorial(1)` give `1` without a special case: `range(2, 1)` is empty and the loop never runs. `s.lower()` turns the text to lower case first, so one list of vowels covers both cases. A function that only `print`s returns `None`, and the caller gets nothing to work with.
