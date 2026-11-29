# Solution

```bash
cat > ~/age.py <<'EOF'
def check_age(age):
    if age < 0:
        raise ValueError("age cannot be negative")
    return age
EOF
python3 -c 'import age; print(age.check_age(30))'
python3 -c 'import age; age.check_age(-1)'
```

`raise` makes the function stop at once and sends an error to whoever called it. `ValueError` is the standard error for "the type is right but the value is not", and the text inside the brackets is the message that the caller sees. When the age is fine the function reaches `return age` and gives it back unchanged, so `0` passes because `0 < 0` is false.

Raising an error is better than returning something like `-1`: a caller that forgets to check a special value carries on with bad data, while an error cannot be ignored by accident. The caller can handle it with `try` and `except ValueError`.
