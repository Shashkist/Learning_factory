# Solution

```bash
labctl start reports
cat /var/log/lab/reports.log
ls -ld /srv/reports
sudo sed -i 's/^port = 8805$/port = 8085/' /etc/lab/reports.conf
sudo chmod 755 /srv/reports
labctl restart reports
curl http://127.0.0.1:8085/
```

There are two separate problems, and fixing one does not fix the other. The log says `Permission denied` on `/srv/reports`, and `ls -ld` shows mode `d---------`: nobody can open the folder, so the service cannot start. `chmod 755` lets everybody read and enter it, while only the owner (root) can write: that is the safe fix. `chmod 777` would also work for the service, but it lets everybody write there, and that is exactly what you should not do.

The second problem is in the config: the port is `8805`, a swapped pair of digits, and it must be `8085`. The `sed` command changes it.

Finally the service must be started again: it never ran, so it has not read the fixed config, and changing files alone does not start anything. `labctl restart reports` starts it (it also starts a stopped service), and `curl` prints `reports ok`.
