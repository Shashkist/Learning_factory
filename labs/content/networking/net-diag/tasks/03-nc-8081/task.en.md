# Is port 8081 open?

`nc` (netcat) tries to connect to a port and tells you what happened. With `-z` it only checks, it sends no data.

1. Run `nc -zv 127.0.0.1 8081`. If a service listens there, `nc` says the connection `succeeded`. If not, it says `Connection refused`.
2. Write `open` or `closed` into `~/nc-8081.txt`: the word alone, in lowercase.

The check asks port `8081` again every time you press it, so your answer has to match the state of the port at that moment.
