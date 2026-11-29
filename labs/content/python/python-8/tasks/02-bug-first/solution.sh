#!/bin/sh
cat > ~/bug/test_clamp.py <<'EOF'
from clamp import clamp


def test_above_high():
    assert clamp(15, 0, 10) == 10


def test_below_low():
    assert clamp(-3, 0, 10) == 0


def test_inside():
    assert clamp(5, 0, 10) == 5
EOF
cd ~/bug
python3 -m pytest -q || true
cat > ~/bug/clamp.py <<'EOF'
def clamp(value, low, high):
    return max(low, min(value, high))
EOF
python3 -m pytest -q
