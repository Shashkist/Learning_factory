# Safe division

Write a Python script `~/safe_div.py` that divides two whole numbers given on the command line.

1. `python3 safe_div.py 10 2` prints `5.0`, and `python3 safe_div.py 7 2` prints `3.5`: the result of a true division, as Python prints it.
2. When the second number is 0, the script prints exactly `cannot divide by zero` and nothing else, with no traceback.
3. In both cases the script ends normally, with exit code 0, and writes nothing to stderr.

The numbers can be negative, and the first one can be 0.

Try it from your home folder: `python3 safe_div.py 5 0`

Hint: dividing by zero makes Python raise `ZeroDivisionError`. A `try` block with an `except` for that error lets the script answer politely instead of crashing. The check runs your script with other numbers than the ones above, so write the rule and not the examples.
