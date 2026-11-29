# Keep the log out of the repository

In `~/project` there is a repository with one commit, `Add README`. A log file, `app.log`, was just added to it with `git add` and is waiting to be committed. Nobody wants log files in the history.

1. Create a `.gitignore` in `~/project` that makes Git ignore every file ending in `.log`, so `*.log`.
2. Commit the result with the message `Ignore log files`. When you are done, the commit must contain `.gitignore` and must not contain `app.log`.
3. `app.log` must stay on the disk, with its content, in `~/project`.

Hint: `git status` shows what is staged and what is not tracked yet. `git show --stat` lists the files of the last commit, and `git log` shows the commits.
