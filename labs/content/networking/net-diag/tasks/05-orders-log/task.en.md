# Why is orders down?

The `orders` service refuses connections on port `5050`: `curl http://127.0.0.1:5050/` does not give you the orders page. Find out why.

1. Read the log of the service: `cat /var/log/lab-diag/orders.log`. It says what went wrong with port `5050`.
2. Find out who is using that port now: `ss -ltnp`, the line of port `5050`.
3. Write the name of that process, the word alone, into `~/blocker.txt`. Case matters.
