# Which commit added the file?

The repository in `~/project` has a history of six commits. One of them is the commit that **added** the file `config.yml` for the first time. Later commits changed it, and one commit only talks about it in its message, so reading the messages is not enough.

1. Find the commit that added `config.yml`.
2. Write its short hash into the file `~/config-commit.txt`: just the hash, on one line, nothing else.

Hint: `git log` lists the commits. Look at the options of `git log` that filter by what happened to a file and by a path. `git show HASH --stat` shows the files of one commit.
