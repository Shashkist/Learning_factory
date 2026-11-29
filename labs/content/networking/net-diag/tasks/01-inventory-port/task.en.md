# Which port does `inventory` use?

Services on this machine listen on TCP ports. The `inventory` service listens on a port that is chosen at random every time the task starts, so you have to look it up.

1. List the listening TCP sockets together with the names of their processes: `ss -ltnp`.
2. Find the line of the process named exactly `inventory`. Its port is the number after the last `:` in the `Local Address` column.
3. Write that number, alone, into `~/port.txt`.

