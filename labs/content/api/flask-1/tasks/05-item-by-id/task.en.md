# One item by its id

Add a route for `GET /items/<id>`, where `<id>` is the number of an item (in Flask: `@app.route("/items/<int:item_id>")`). It answers the item as JSON when it exists.

When no item has that id, it must answer the status `404` with a JSON body like `{"error": "item not found"}`.

1. Add the route to `~/app/app.py`.
2. Try an item that exists: `curl -i http://127.0.0.1:5000/items/1`.
3. Try an id that no item has, and read the first line of the reply: `curl -i http://127.0.0.1:5000/items/777`.

Hint: `curl -i` prints the status line. The status is what a client looks at first, before the body.
