# Your own functions

Write a Python file `~/utils.py` with three functions. Each one must `return` its result (not `print` it).

1. `is_even(n)` returns `True` if `n` is even and `False` otherwise. `is_even(4)` is `True`. Zero and negative numbers count too.
2. `factorial(n)` returns `n!`, the product `1 * 2 * ... * n`. `factorial(5)` is `120`, and `factorial(0)` is `1`.
3. `count_vowels(s)` returns how many of the letters `a`, `e`, `i`, `o`, `u` the text holds, upper or lower case. `count_vowels("hello")` is `2`. The letter `y` is not a vowel.

Try it: `cd ~ && python3 -c "import utils; print(utils.factorial(5))"`.

Hint: a function starts with `def name(parameter):` and ends its work with `return value`.
