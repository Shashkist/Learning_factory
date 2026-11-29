#!/bin/sh
cat > ~/age.py <<'EOS'
def check_age(age):
    if age < 0:
        raise ValueError("age cannot be negative")
    return age
EOS
