# Tests for slugify

The folder `~/slug` holds `slugify.py` with a function `slugify(text)` that turns a title into a web address part:

- it makes the text lower case,
- every run of characters that are not ASCII letters or digits becomes one `-`,
- a `-` at the start or at the end is removed.

For example `slugify("Hello, World!")` is `hello-world`, `slugify("  many   spaces  ")` is `many-spaces` and `slugify("--x--")` is `x`.

Write `~/slug/test_slugify.py` with at least 3 test functions. A test is a function whose name starts with `test_`; it calls `slugify` and checks the answer. Then run `pytest` in `~/slug`: every test must pass. Do not change `slugify.py`.

Hint: start the file with `from slugify import slugify`. One test is one function: three checks inside one function count as one test.
