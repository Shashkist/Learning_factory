#!/bin/sh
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
cd ~/raises && python3 -m pytest -q
