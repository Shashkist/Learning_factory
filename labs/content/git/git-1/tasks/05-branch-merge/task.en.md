# A branch, a commit and a merge

`~/project` is a repository on the branch `main` with two commits and a clean working folder. Add a login feature on its own branch and bring it back to `main`.

1. Create a branch named `feature` and switch to it.
2. On `feature`, create a file `login.py` (any content) and commit it with the message `Add login`.
3. Switch back to `main` and merge `feature` into it. At the end `main` must contain `login.py` and the `Add login` commit.

Hint: `git switch -c NAME` creates a branch and switches to it, and `git switch main` goes back. `git merge NAME` brings the commits of that branch into the branch you are on. `git branch` and `git log --oneline` show where you are.
