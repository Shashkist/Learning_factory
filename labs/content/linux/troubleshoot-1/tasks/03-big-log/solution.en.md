# Solution

```bash
du -a /var/log/lab | sort -n | tail -n 3
sudo truncate -s 0 /var/log/lab/debug-trace.log
du -a /var/log/lab
```

`du -a` prints the size of every file, and `sort -n | tail` shows the biggest ones: `debug-trace.log` is the biggest (about 9 MiB), and `access.log` is the runner-up that looks more important but is not the problem.

`truncate -s 0` makes the file empty but keeps the same file (the same inode). That matters here: a root process keeps `debug-trace.log` open and appends to it. If you delete the file, the process goes on writing into the deleted file, the disk space is not freed, and the new file stays empty. Truncating in place frees the space and the writer carries on, appending to the now small file. `sudo sh -c ': > /var/log/lab/debug-trace.log'` does the same.

Do not stop the writer and do not empty the other logs: they are evidence for whoever investigates later.
