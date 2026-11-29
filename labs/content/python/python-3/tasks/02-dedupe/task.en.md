# Remove duplicates

Write a Python script `~/dedupe.py` that removes the repeated words from its arguments and keeps the order.

1. `python3 dedupe.py` and a list of words prints the words without duplicates, on one line, separated by single spaces.
2. Each word stays where it first appeared.

Try it: `python3 dedupe.py pear apple pear fig apple` should print `pear apple fig`.

Hint: the words are in `sys.argv[1:]`. Go over them one by one and add a word to a new list only if you have not seen it yet. A `set` is a fast way to remember what you saw, but sorting the words would lose the order.
