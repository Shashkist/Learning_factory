#!/bin/sh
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
cd ~/slug && python3 -m pytest -q
