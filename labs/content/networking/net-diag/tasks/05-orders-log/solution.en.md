# Solution

```bash
cat /var/log/lab-diag/orders.log
ss -ltnp 'sport = :5050'
ss -H -ltnp 'sport = :5050' | grep -o '(("[^"]*"' | tr -d '("' > ~/blocker.txt
cat ~/blocker.txt
```

The log says `bind 127.0.0.1:5050 failed: [Errno 98] Address already in use`. The service could not start because another process already holds the port. A port can have only one listener.

The log does not say who the other process is. `ss -ltnp 'sport = :5050'` does: at the end of the line, `users:(("batch-sync",pid=...))`. The name between the quotes is the answer. It is not `orders`, because orders is the service that could not start.
