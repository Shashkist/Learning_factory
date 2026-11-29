# Solution

```bash
ss -ltnp
ss -H -ltnp 'sport = :9090' | grep -o 'pid=[0-9]*' | cut -d= -f2 > ~/pid.txt
cat ~/pid.txt
```

`ss -ltnp` shows `users:(("reports",pid=1234,fd=3))` at the end of the line of port `9090`. The number after `pid=` is the PID. The filter `'sport = :9090'` keeps only the lines whose source port is `9090`, so `grep -o` and `cut` are left with one number.

`pgrep -x reports` gives the same PID. Your own shell has a different PID (`echo $$`), and `1` is the init process: neither one listens on this port. The PID belongs to one run of the service. After a restart it is a new number, so a PID written earlier fails.
