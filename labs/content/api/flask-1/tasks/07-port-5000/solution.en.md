# Solution

Change the last line of `~/app/app.py` to:

```python
    app.run(host="127.0.0.1", port=5000)
```

and run it again with `python3 ~/app/app.py`. A server listens on one address and one port. `127.0.0.1` means "only this machine", and the port is the door number on that address: a client that asks port `5000` never reaches a server on `5050`. If the old copy still runs, the new one cannot take its port and stops with `Address already in use`, so stop the old one with Ctrl+C first.

With `host="0.0.0.0"` the app also listens on the other addresses of the machine; in this lab `127.0.0.1` is enough.
