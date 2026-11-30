# Add a health route

The folder `~/app` holds a small Flask app in the file `~/app/app.py`. It has a list of items in memory and no routes yet. A **route** connects a URL to a Python function.

1. Open `~/app/app.py` (for example with `nano ~/app/app.py`) and add a route for `GET /health` above the last two lines. It must answer `{"status": "ok"}` as JSON.
2. Run the app with `python3 ~/app/app.py`. It stays in the foreground, so open a second terminal to talk to it.
3. Try it: `curl http://127.0.0.1:5000/health`.

Hint: put `@app.route("/health")` above a function, and `jsonify({...})` turns a dictionary into a JSON reply. The check stops a copy that you left running and starts its own.
