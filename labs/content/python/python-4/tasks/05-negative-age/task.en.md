# A negative age

Write a Python file `~/age.py` with a function `check_age(age)` for whole numbers.

1. For an age that is negative, `check_age(-1)` for example, the function raises a `ValueError` with the message `age cannot be negative`.
2. For any other age, `check_age(30)` for example, the function returns the age unchanged. `0` is a valid age.

The file only defines the function, other code will import it.

Try it from your home folder: `python3 -c 'import age; print(age.check_age(30)); age.check_age(-1)'` prints `30` and then ends with a `ValueError` traceback that shows your message.

Hint: `raise ValueError("...")` stops the function with an error. The check calls `check_age` with several ages that are not in this text, and it reads the type of the error and its message exactly.
