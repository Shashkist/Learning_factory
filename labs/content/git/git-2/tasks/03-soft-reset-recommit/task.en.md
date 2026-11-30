# Redo the last commit with a better message

`~/project` is a repository on `main`. The last commit has a bad message, `wip stuff`, and it adds `login.py`.

Undo that commit **but keep its changes** (so `login.py` stays staged), then commit again with the message `Add login page`. At the end the history is `Add README`, `Add app.py`, `Add login page`, and `wip stuff` is gone.

Hint: `git reset` moves the branch back. The option `--soft` keeps the changes staged. `HEAD~1` means one commit before the last. Then `git commit -m "..."`.
