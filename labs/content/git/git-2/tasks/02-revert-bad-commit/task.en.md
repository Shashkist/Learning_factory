# Undo a bad commit and keep the history

`~/project` is a repository on `main` with four commits. The third one, `Enable debug mode`, switched debugging on in `app.py` by mistake. The commit `Add tests` came after it.

Undo the bad commit **with a new commit**, so that the history stays: the old commits are still there and nobody has to rewrite anything.

Hint: `git log --oneline` shows the commits and their short hashes. `git revert HASH` creates a commit that does the opposite of the commit `HASH`.
