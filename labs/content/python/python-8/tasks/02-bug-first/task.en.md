# The failing test first

The folder `~/bug` holds `clamp.py` with `clamp(value, low, high)`. It should return `low` when the value is below the range, `high` when it is above the range, and the value itself otherwise. It has a bug: `clamp(15, 0, 10)` gives 15, not 10.

1. Write `~/bug/test_clamp.py` with a test that FAILS because of the bug. Run `pytest` in `~/bug` and see it fail. Add tests for the other two cases too.
2. Only then fix `~/bug/clamp.py`, until `pytest` is green.

The check keeps its own copy of the buggy code: your tests must fail on it, and they must pass on your fixed `clamp.py`, which also gets other inputs.

Hint: a test for a bug is the first thing you write, so that you know the test can fail.
