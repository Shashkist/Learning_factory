# One test, many cases

The folder `~/param` holds `fizzbuzz.py` with `fizzbuzz(n)`: `"Fizz"` for multiples of 3, `"Buzz"` for multiples of 5, `"FizzBuzz"` for multiples of 15, and `str(n)` for any other number.

Write `~/param/test_fizzbuzz.py` with ONE test function under `@pytest.mark.parametrize` that runs at least 5 cases. Run `pytest` in `~/param`: all the cases must pass. Do not change `fizzbuzz.py`.

The check also runs your tests against changed versions of `fizzbuzz`, each of which breaks one of the three words. Your cases have to cover them all.

Hint: `@pytest.mark.parametrize("n, want", [(1, "1"), ...])` goes right above `def test_fizzbuzz(n, want):`, and the function gets `n` and `want` as parameters.
