# Solution

```bash
cat > ~/basket.py <<'EOF'
def add_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items
EOF
python3 -c 'import basket; print(basket.add_item("a")); print(basket.add_item("b"))'
```

The trap: with the natural `def add_item(item, items=[])` the second call prints `["a", "b"]`, not `["b"]`. A default value is created once, when Python runs the `def` line, and not again on every call. So the empty list in `items=[]` is one single list that every call without `items` shares. A list is mutable, `items.append(item)` changes that shared list, and the changes pile up between calls.

The fix is `items=None`: `None` cannot be changed, and `if items is None: items = []` makes a brand new list inside the function, on every call. Use a default that is immutable (`None`, a number, a string, a tuple) and build the mutable value inside the function.
