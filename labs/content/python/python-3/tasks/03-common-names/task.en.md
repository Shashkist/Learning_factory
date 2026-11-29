# Names in both files

The files `~/a.txt` and `~/b.txt` each hold a list of names, one name per line. Write a Python script `~/common.py` that finds the names that are in both.

1. `python3 common.py F1 F2` prints the names that are in both `F1` and `F2`, sorted alphabetically, one name per line.
2. A name that repeats is printed once, and a blank line is not a name.
3. Upper and lower case letters are different (`Tal` is not `tal`). If nothing is in common, it prints nothing.

Try it from your home folder: `python3 common.py a.txt b.txt`

Hint: read each file into a `set` of names (strip every line), and use `&` to get the names that are in both sets. `sorted(...)` gives them in order.
