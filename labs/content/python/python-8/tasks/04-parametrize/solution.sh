#!/bin/sh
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
cd ~/param && python3 -m pytest -q
