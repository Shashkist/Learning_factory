# Fix orders and prove it

Port `5050` is held by a process that is not `orders` (the log `/var/log/lab-diag/orders.log` says so). Free the port, start the real service, and prove that it answers.

1. Stop the process that holds port `5050`. Find its name or PID with `ss -ltnp`, then use `pkill NAME` or `kill PID`.
2. Start the orders service with `~/orders/start.sh`. It returns when the service answers, and it refuses while the port is still held.
3. Save the page of the service with `curl -s http://127.0.0.1:5050/ > ~/orders-reply.txt`. The page starts with `orders ok` and holds a code that is different every time the task starts, so it cannot be typed from memory.

Save it with `curl -s`, not `curl -i`: the file must hold the page only, without the HTTP headers.
