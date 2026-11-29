# Solution

```bash
cat > ~/trap/test_discount.py <<'EOF'
from discount import discount


def test_quarter_off():
    assert discount(200, 25) == 150


def test_no_discount():
    assert discount(80, 0) == 80


def test_everything_off():
    assert discount(50, 100) == 0
EOF
cd ~/trap && pytest
```

The given test calls `discount(200, 25)` and has no `assert`. A test fails only when something inside it raises an error, and nothing checks the result, so this test always passes: it stays green if `discount()` returns 0, or a wrong number, or the wrong thing altogether. A green run proves nothing about the code if the tests do not check it.

The fix is to compare the result with the answer you expect, with an `assert`, for inputs that tell a right function from a broken one: a real percent (`200, 25`), no discount at all (`80, 0`) and everything off (`50, 100`). A good way to test your tests is to break the code on purpose and see that `pytest` turns red.
