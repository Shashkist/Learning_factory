# Solution

```bash
labctl start shop-metrics
cat /var/log/lab/shop-metrics.log
sudo sed -i 's/^port = 9000$/port = 9100/' /etc/lab/shop-metrics.conf
labctl start shop-metrics
curl http://127.0.0.1:9100/
curl http://127.0.0.1:9000/
```

The first start fails, and the log says why: port `9000` is already in use. Only one program can listen on a port, and `shop-api` got there first. You can also see who holds a port with `ss -ltn`.

The service that is already running and serving customers stays where it is, and the new one moves. So change the `port` line of `shop-metrics` to `9100` and start it. Because it never ran with the new config, `labctl start` is enough (`labctl restart shop-metrics` works too).

Moving `shop-api` instead, or stopping it so that `shop-metrics` can take `9000`, fixes the log line but breaks the customers, so it is not a fix. Both `curl` commands now answer: `shop-metrics ok` on `9100` and `shop-api ok` on `9000`.
