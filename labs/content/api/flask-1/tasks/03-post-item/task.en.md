# Create an item with POST

Add a route for `POST /items`. The client sends a JSON body like `{"name": "tea"}`. The route creates a new item with a new whole-number `id` that no other item has, stores it in `ITEMS`, and answers the new item as JSON with the status `201` (Created).

1. Add the route to `~/app/app.py`. A route accepts only GET unless you say `methods=["POST"]`.
2. Run the app and try it from a second terminal:
   `curl -i -X POST -H 'Content-Type: application/json' -d '{"name": "tea"}' http://127.0.0.1:5000/items`
3. Ask for `GET /items` again: the new item must be in the list.

Hint: `request.get_json()` reads the JSON body, and `return jsonify(item), 201` sets the status.
