#!/bin/sh
cat > ~/trap/test_discount.py <<'EOF'
from discount import discount


def test_quarter_off():
    assert discount(200, 25) == 150


def test_no_discount():
    assert discount(80, 0) == 80


def test_everything_off():
    assert discount(50, 100) == 0
EOF
cd ~/trap && python3 -m pytest -q
