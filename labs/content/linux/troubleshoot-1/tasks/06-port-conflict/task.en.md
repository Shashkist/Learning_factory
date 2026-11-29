# Two services, one port

The shop runs two services. `shop-api` answers on port `9000` and works. `shop-metrics` is configured for the same port, so it cannot start. Their configs are `/etc/lab/shop-api.conf` and `/etc/lab/shop-metrics.conf`, and you need `sudo` to edit them.

Try `labctl start shop-metrics` and read the reason in its log, `/var/log/lab/shop-metrics.log`. Then fix it so that both services run: `shop-api` stays on `9000`, and `shop-metrics` moves to port `9100`.

Do not stop `shop-api`: customers are using it right now.

Check it with `curl http://127.0.0.1:9100/` and `curl http://127.0.0.1:9000/`.
