# The smallest shared multiple

Write a Python script `~/divisible.py` that takes two positive whole numbers `A` and `B` and prints the smallest positive whole number that both `A` and `B` divide.

1. `python3 ~/divisible.py 7 5` prints `35`.
2. Use a `while` loop: start with a candidate and move to the next one until both numbers divide it.
3. It prints only that number and ends normally.

Hint: the arguments arrive as strings, so turn them into numbers with `int()`. `n % a == 0` is true when `a` divides `n`. Keep going `while` the candidate is not divisible by both.
