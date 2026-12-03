# Solution

```python
@app.route("/items", methods=["POST"])
def add_item():
    data = request.get_json()
    item = {"id": len(ITEMS) + 1, "name": data["name"]}
    ITEMS.append(item)
    return jsonify(item), 201
```

`methods=["POST"]` lets the same URL `/items` answer a POST besides the GET route. `request.get_json()` returns the body as a Python dictionary. The new id is the next number (`len(ITEMS) + 1` is enough while nothing is deleted), the item is appended to the list, and `, 201` after the reply sets the status `201 Created`, which says that something new now exists. A status `200` would also work for a client, but `201` is the right word for "created".

The data lives in memory: stop the app and the new items are gone, the list starts again from the two seed items.
