# Start the lab API

A small web service, an API, is provided on this machine. It is written with Flask and it is not running yet.

1. Start it with `python3 /opt/lab-api/app.py`. It stays in the foreground and prints a few lines. Open a second terminal, or end the command with `&`, so that you can keep working while it runs.
2. Ask it for its items: `curl http://127.0.0.1:5000/items`. The reply is JSON.
3. Save that reply in the file `~/items.txt`.

The API listens on `127.0.0.1`, port `5000`, inside this machine only.

Hint: `curl -s` hides the progress meter, and `>` sends the reply into a file. Every item has a `code` that is new each time the API starts, so a reply from an earlier start no longer matches.
