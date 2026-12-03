# Solution

```python
@app.route("/items")
def list_items():
    return jsonify(ITEMS)
```

`ITEMS` is a list of dictionaries, and `jsonify` turns it into a JSON list: `[{"id": 1, "name": "pen"}, {"id": 2, "name": "notebook"}]`. A list at the top level is the usual shape for "all the items" and is easy for a client to loop over. Wrapping it in an object such as `{"items": [...]}` is a different contract: the client would have to know the extra key.

Check it with `curl -s http://127.0.0.1:5000/items`.
