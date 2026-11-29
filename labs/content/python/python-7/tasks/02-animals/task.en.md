# Animals that speak

Write a Python file `~/animals.py` with three classes. Dogs and cats are animals, so they inherit from the same parent.

1. `Animal(name)` keeps the name in `.name`. Its `speak()` method returns the text `...`.
2. `Dog` inherits from `Animal`. Its own `speak()` returns `Woof!`.
3. `Cat` inherits from `Animal`. Its own `speak()` returns `Meow!`.

`speak()` returns the text with `return`. It does not print it.

Try it:

```python
rex = Dog("Rex")
print(rex.name, rex.speak())
print(Animal("Generic").speak())
```

Hint: `class Dog(Animal):` makes `Dog` a child of `Animal`. The child gets `__init__` and `.name` for free, and writing a method with the same name in the child replaces the parent's version for that class.
