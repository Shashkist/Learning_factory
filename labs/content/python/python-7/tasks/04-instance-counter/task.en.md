# Counting visitors

Write a Python file `~/counter.py` with a class `Visitor` that counts how many visitors were ever created.

1. `Visitor(name)` stores the name in `.name`.
2. `Visitor.count` is a number that belongs to the class itself. It is `0` before any visitor exists, and it goes up by one every time a `Visitor` is created.
3. Every visitor sees the same number: `v.count` and `Visitor.count` always agree.

Try it in `python3` (not in `counter.py`, which keeps only the class), after `from counter import Visitor`:

```python
print(Visitor.count)
a = Visitor("Dana")
b = Visitor("Omer")
print(Visitor.count, a.count, b.count)
```

This prints `0` and then `2 2 2`.

Hint: a name written in the class body, outside every method, belongs to the class. Inside `__init__` you can reach it by the class name: `Visitor.count`.
