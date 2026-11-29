# Solution

```bash
cat > ~/raises/test_ages.py <<'EOF'
import pytest
from ages import parse_age


def test_ok():
    assert parse_age("42") == 42


def test_not_a_number():
    with pytest.raises(ValueError):
        parse_age("abc")


def test_negative():
    with pytest.raises(ValueError):
        parse_age("-1")


def test_too_big():
    with pytest.raises(ValueError):
        parse_age("151")
EOF
cd ~/raises && pytest
```

`with pytest.raises(ValueError):` passes only when the code inside the block raises `ValueError`; if no error comes, the test fails. The two kinds of mistake are two tests: text that is not a number (`"abc"`), and a number that is not allowed (`"-1"`, `"151"`). A test suite that skips one kind lets a bug of that kind through.
