# Run the app on port 5000

The app now works, but it ends with `app.run(host="127.0.0.1", port=5050)`: it listens on port 5050. Everything else in this lab, and the tools that use your API, expect port `5000`.

1. Change the port in the last line of `~/app/app.py` to `5000`.
2. Run it again with `python3 ~/app/app.py` (stop the old copy first with Ctrl+C) and try `curl http://127.0.0.1:5000/items`.

The whole API must behave as before, now on port 5000.

Hint: it is one number in the call `app.run(...)`. The check stops any copy that you left running and starts its own.
