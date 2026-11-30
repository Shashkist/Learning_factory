# Refuse a bad POST

Right now `POST /items` trusts everything the client sends. Make it refuse a body that has no usable name.

A usable `name` is a non-empty string. These bodies are not usable, and each must answer the status `400` with a JSON body like `{"error": "name is required"}`, and store nothing: `{}`, `{"title": "x"}`, `{"name": ""}`, `{"name": 123}` and a JSON list such as `["x"]`.

A body that is not JSON at all (plain text, or broken JSON) must answer `400`, `415` or `422`, and must not crash the app. A good `POST /items` must keep answering `201`.

Hint: `request.get_json(silent=True)` gives `None` instead of failing when the body is not JSON. Check the body before you append to `ITEMS`.
