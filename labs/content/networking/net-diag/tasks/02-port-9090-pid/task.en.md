# Who holds port 9090?

A process listens on port `9090`. Find out which one, and write its PID.

1. List the listening sockets with their processes: `ss -ltnp`.
2. On the line of port `9090`, find `pid=` followed by a number. That number is the PID.
3. Write the PID, alone, into `~/pid.txt`.

Do not use the PID of your own shell. The service is restarted whenever the task starts, so its PID is different every time.
