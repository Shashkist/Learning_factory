# Solution

```bash
cat /etc/lab/webapp.conf
sudo sed -i 's/^port = 8081$/port = 8080/' /etc/lab/webapp.conf
labctl restart webapp
curl http://127.0.0.1:8080/
```

The config has two lines that look like they talk about the port. The first one is only a comment (it starts with `#`), and the app ignores it: the comment says that `8080` is applied automatically, which is simply wrong. The line the app really reads is `port = 8081`, and that is where the app listens. A misleading comment is a classic trap: trust the line that the program reads, and then check the behaviour.

Changing the file is not enough. An app reads its config when it starts, so the running process still listens on `8081` until you restart it with `labctl restart webapp`. After the restart, `curl` on `8080` prints `webapp ok`, and `8081` is free.

You can edit the file with `sudo nano /etc/lab/webapp.conf` as well. `sed -i` does the same change in one command.
