# List the items

The app has a Python list `ITEMS` with two items, `pen` and `notebook`. Add a route for `GET /items` that answers the whole list as JSON.

1. Add the route to `~/app/app.py`, above the last two lines.
2. Run `python3 ~/app/app.py` and look at it from a second terminal: `curl -i http://127.0.0.1:5000/items`.

The top level of the reply must be a JSON list `[...]` of objects with an `id` and a `name`, not an object that wraps the list.

Hint: `jsonify(ITEMS)` turns the list into a JSON reply.
