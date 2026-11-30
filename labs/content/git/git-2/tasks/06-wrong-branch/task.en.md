# A commit on the wrong branch

`~/project` is a repository on `main` with three commits: `Add README`, `Add app.py` and `Add search`. The commit `Add search` (it adds `search.py`) was made on `main` by mistake. It belongs on the branch `feature`, which points at `Add app.py`.

Move the commit: `feature` must get `Add search`, and `main` must end at `Add app.py` again. Do not lose the commit on the way, and leave a clean working folder.

Hint: `git log --oneline` on both branches shows where the commit is. Think about which branch you fix first.
