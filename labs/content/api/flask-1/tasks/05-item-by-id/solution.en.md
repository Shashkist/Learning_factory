# Solution

```python
@app.route("/items/<int:item_id>")
def get_item(item_id):
    for item in ITEMS:
        if item["id"] == item_id:
            return jsonify(item)
    return jsonify({"error": "item not found"}), 404
```

The part that most first versions get wrong is the last line. `return jsonify({"error": "item not found"})` looks right: the body says that the item is missing. But Flask gives it the default status `200 OK`, and `200` tells every client that the request worked. A program that calls your API checks the status code, not the words in the body, so it would treat the error text as a real item. The `, 404` at the end sets the status `404 Not Found`, and now the status and the body say the same thing.

Compare the two with `curl -i http://127.0.0.1:5000/items/777`: look at the first line, `HTTP/1.1 404 NOT FOUND` against `HTTP/1.1 200 OK`. The `<int:item_id>` part makes Flask turn the number in the URL into a Python integer; for `/items/abc` there is no such route, and Flask answers `404` by itself.
