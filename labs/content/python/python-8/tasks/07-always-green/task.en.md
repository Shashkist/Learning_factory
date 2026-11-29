# A green run

The folder `~/trap` holds `discount.py` with `discount(price, percent)`, the price after taking `percent` off: `discount(200, 25)` is 150, `discount(80, 0)` is 80 and `discount(50, 100)` is 0. It also holds `test_discount.py`.

Run `pytest` in `~/trap`: it is green. Is `discount()` protected by that test?

Replace `~/trap/test_discount.py` with tests (at least 2) that really protect `discount()`: if somebody breaks the function, `pytest` has to turn red. The check runs your tests against the real `discount.py` and against broken copies of it. Do not change `discount.py`.

Hint: ask what happens to your tests if the body of `discount()` becomes `return 0`.
