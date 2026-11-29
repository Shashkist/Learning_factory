# Solution

```bash
ss -ltnp
ss -H -ltnp | grep '"inventory"' | awk '{print $4}' | sed 's/.*://' > ~/port.txt
cat ~/port.txt
```

`ss -ltnp` lists the listening (`-l`) TCP (`-t`) sockets with numeric ports (`-n`) and the process behind each one (`-p`). The process is the `users:(("inventory",pid=...))` part at the end of the line.

Two services have similar names here: `inventory` and `inventory-db`. They listen on different ports, and only one of them is the service you were asked about. A search for the text `inventory` matches both lines, so match the whole name, including the quotes: `grep '"inventory"'`. Writing the port of `inventory-db` is the classic mistake, and the check says so in its hint.

The port is the number after the last colon of the `Local Address` column, for example `127.0.0.1:23456`. The port changes on every setup, so do not copy a number from an earlier run.
