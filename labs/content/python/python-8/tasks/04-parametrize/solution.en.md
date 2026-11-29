# Solution

```bash
cat > ~/param/test_fizzbuzz.py <<'EOF'
import pytest
from fizzbuzz import fizzbuzz


@pytest.mark.parametrize(
    "n, want",
    [(1, "1"), (3, "Fizz"), (5, "Buzz"), (15, "FizzBuzz"), (7, "7")],
)
def test_fizzbuzz(n, want):
    assert fizzbuzz(n) == want
EOF
cd ~/param && pytest
```

`@pytest.mark.parametrize` runs the same function once for every row, and each row is its own test in the report. The cases are chosen on purpose: a multiple of 3, a multiple of 5, a multiple of 15, and plain numbers. Five rows that all test the same thing would be green and still miss a bug.
