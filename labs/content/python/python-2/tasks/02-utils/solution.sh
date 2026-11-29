#!/bin/sh
cat > ~/utils.py <<'EOS'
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
EOS
