# Solution

```bash
cat > ~/bug/test_clamp.py <<'EOF'
from clamp import clamp


def test_above_high():
    assert clamp(15, 0, 10) == 10


def test_below_low():
    assert clamp(-3, 0, 10) == 0


def test_inside():
    assert clamp(5, 0, 10) == 5
EOF
cd ~/bug && pytest
```

`pytest` fails on `test_above_high`: that is the bug, shown by a test. Now fix `~/bug/clamp.py`:

```bash
cat > ~/bug/clamp.py <<'EOF'
def clamp(value, low, high):
    return max(low, min(value, high))
EOF
cd ~/bug && pytest
```

Writing the failing test first proves that the test can fail, so a green run later means something. It also keeps the bug from coming back: the test stays in the project.
