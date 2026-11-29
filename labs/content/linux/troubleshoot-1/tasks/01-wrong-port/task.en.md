# The app answers on the wrong port

The web app `webapp` should answer on port `8080`, but nobody gets an answer there. Its config file is `/etc/lab/webapp.conf` (it belongs to root, so you need `sudo` to edit it).

Find out why, and make the app answer on `8080`. The lab gives you a small tool, `labctl`, that controls the services: `labctl status webapp` shows if the app runs, and `labctl restart webapp` starts it again.

To see the answer, run `curl http://127.0.0.1:8080/`. It should print `webapp ok`.

Hint: read the whole config file, and think about when an app reads its config.
