# Solution

```bash
ss -ltnp 'sport = :5050'
pkill batch-sync
~/orders/start.sh
curl -s http://127.0.0.1:5050/ > ~/orders-reply.txt
cat ~/orders-reply.txt
```

`ss -ltnp` names the holder of port `5050`: `batch-sync`. `pkill batch-sync` stops it (`kill PID` with the PID from `ss` does the same). Only then can `~/orders/start.sh` bind the port: while the port is held, the script prints `Address already in use` and exits with an error, as the log said.

Once `orders` answers, `curl -s` fetches its page, which starts with `orders ok` and holds a code that setup chose at random. The check asks the service again and compares the file with the page it gets now, so the file must be a copy of the real page: a stale copy, a page of another server or a hand-written `orders ok` all fail. With `curl -i` the file would also hold the HTTP headers, so it would not be equal to the page.
