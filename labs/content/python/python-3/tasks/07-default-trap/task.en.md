# A basket of items

Write a Python file `~/basket.py` with a function `add_item(item, items)` for a shopping basket, where `items` is optional.

1. `add_item(item)` returns a new list that holds only `item`.
2. `add_item(item, items)` returns a list that holds the items of `items` first, and then `item`.
3. Every call gives its own list: `add_item("a")` and then `add_item("b")` give `["a"]` and `["b"]`, and the second call never contains `"a"`.

Try it from your home folder: `python3 -c 'import basket; print(basket.add_item("a")); print(basket.add_item("b"))'`

Hint: the check imports your file and calls `add_item` a few times, in a few ways: with only an item, with a list, and with `items=` written out. Run the lines of the example yourself and read what the second call returns before you say it is done.
