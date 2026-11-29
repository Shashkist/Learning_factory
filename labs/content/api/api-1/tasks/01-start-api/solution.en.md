# Solution

```bash
python3 /opt/lab-api/app.py &
curl -s http://127.0.0.1:5000/items > ~/items.txt
```

The first line starts the API in the background, so the terminal stays free. If you prefer, run it in the foreground in one terminal and use a second terminal for `curl`. The API must keep running: the check asks it for the current reply and compares it with your file.

`curl` sends a `GET` request by default. The server answers with a status code (here `200`) and a body, and `curl` prints the body. The option `-s` is "silent": it removes the progress meter, so the file holds only the reply. If the first `curl` answers `Connection refused`, the API has not finished starting: wait a second and try again.

Use `curl -i` to see the status line and the headers too, and `curl -s ... | jq .` to read the JSON in a tidy layout. Do not save the headers into `~/items.txt`: the file must be JSON.
