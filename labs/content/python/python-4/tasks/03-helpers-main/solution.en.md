# Solution

```bash
cat > ~/helpers.py <<'EOF'
def greet(name):
    return "Hello, " + name + "!"
EOF
cat > ~/main.py <<'EOF'
import sys
from helpers import greet

print(greet(sys.argv[1]))
EOF
python3 main.py Dana
```

A file with Python code is a module. `from helpers import greet` makes Python find `helpers.py` next to the script, run it once, and give `main.py` the function `greet`. The function **returns** the text, so the caller decides what to do with it: here `main.py` prints it. If `greet` printed the text itself, `main.py` would have nothing to print, and `print(greet(...))` would show `None`.

Keeping the function in its own file is what makes it reusable: any other script can import `greet` without copying it.
