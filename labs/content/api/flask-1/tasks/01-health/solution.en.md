# Solution

Add this above the last two lines of `~/app/app.py`:

```python
@app.route("/health")
def health():
    return jsonify({"status": "ok"})
```

Run `python3 ~/app/app.py` and, in a second terminal, `curl -i http://127.0.0.1:5000/health`. The decorator `@app.route("/health")` tells Flask that a request for `/health` runs the function under it. `jsonify` builds the reply, sets the status `200` and marks the body as JSON (`Content-Type: application/json`). A plain string would be marked as HTML.

The app stays in the foreground: stop it with Ctrl+C when you are done, or leave it running. A route answers `GET` by default.
