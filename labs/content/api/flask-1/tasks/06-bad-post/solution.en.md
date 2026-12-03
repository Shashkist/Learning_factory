# Solution

```python
@app.route("/items", methods=["POST"])
def add_item():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("name"), str) or not data["name"].strip():
        return jsonify({"error": "name must be a non-empty string"}), 400
    item = {"id": len(ITEMS) + 1, "name": data["name"]}
    ITEMS.append(item)
    return jsonify(item), 201
```

The check comes first and returns early, so nothing is appended to `ITEMS` for a bad request. With `silent=True`, a body that is not JSON gives `None`, and `None` is not a dictionary, so it gets the same `400`. The three tests are: the body is a JSON object, `name` is a string (so `123` fails), and it is not empty (so `""` and spaces fail). `400 Bad Request` says that the client sent something the server cannot use, and the `"error"` key tells the client what to fix. Answering `200` with an error text would hide the problem, as it did for the missing item.
