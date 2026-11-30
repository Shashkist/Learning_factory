# Merge a branch and resolve the conflict

`~/project` is a repository on the branch `main`. The branch `feature` and `main` both changed the `status:` line of `notes.txt`, so merging them will conflict.

1. On `main`, run `git merge feature`. Git stops: `notes.txt` is in conflict.
2. Edit `notes.txt`: remove the conflict markers and keep **both** `status:` lines, plus the `title:` and `footer:` lines, each once.
3. Stage the file and commit the merge (any message).

At the end `main` must be a merge commit of the two branches.

Hint: `git status` shows the file in conflict. The markers are the lines `<<<<<<<`, `=======` and `>>>>>>>`. After you fix the file, `git add notes.txt` and `git commit`.
