#!/bin/sh
cat > ~/helpers.py <<'EOS'
def greet(name):
    return "Hello, " + name + "!"
EOS
cat > ~/main.py <<'EOS'
import sys
from helpers import greet

print(greet(sys.argv[1]))
EOS
