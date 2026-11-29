# A module and a main script

Split a small program into two files.

1. In `~/helpers.py` define a function `greet(name)` that **returns** the text `Hello, NAME!`, with the name in place of `NAME`. For `Dana` it returns `Hello, Dana!`. It returns the text, it does not print it.
2. In `~/main.py` import `greet` from `helpers`, and print exactly what `greet` returns for the name given on the command line: `python3 main.py Dana` prints `Hello, Dana!`.

`main.py` prints that one line and nothing else on stdout, and nothing at all on stderr.

Try it from your home folder: `python3 main.py Dana`

Hint: `from helpers import greet` works because Python looks for `helpers.py` in the folder of the script that you run. The check also puts a different `helpers.py` next to a copy of your `main.py`, so `main.py` has to use the `greet` that it imports.
