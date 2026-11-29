# Solution

```bash
nc -zv 127.0.0.1 8081
echo closed > ~/nc-8081.txt
```

Nothing listens on `8081` in this lab, so `nc -zv 127.0.0.1 8081` prints `Connection refused` and exits with an error: the port is `closed`. When a service listens there, `nc` prints `succeeded` and exits with 0: the port is `open`.

You can let the shell decide:

```bash
if nc -z -w 2 127.0.0.1 8081; then echo open; else echo closed; fi > ~/nc-8081.txt
```

The exit code is the answer: 0 means open, anything else means closed. `-w 2` gives up after two seconds. If you start a server on `8081` later, the right word becomes `open`, and the check follows the port.
