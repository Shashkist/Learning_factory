# Solution

```bash
cat > ~/slug/test_slugify.py <<'EOF'
from slugify import slugify


def test_basic():
    assert slugify("Hello, World!") == "hello-world"


def test_spaces():
    assert slugify("  many   spaces  ") == "many-spaces"


def test_dashes():
    assert slugify("--x--") == "x"


def test_digits():
    assert slugify("Python 3 Rocks") == "python-3-rocks"
EOF
cd ~/slug && pytest
```

`pytest` collects every function whose name starts with `test_` in a file whose name starts with `test_`. Each test calls the function with an input and uses `assert` to say what the answer must be; a failing `assert` makes the test fail and `pytest` show both sides. Use one test per behaviour, so that a red test tells you which behaviour broke.
