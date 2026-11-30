# Solution

```bash
cd ~/project
git reset --soft HEAD~1
git status                 # login.py is staged
git commit -m "Add login page"
git log --oneline
```

`git reset --soft HEAD~1` moves `main` one commit back and leaves the index and the working folder alone, so the content of `wip stuff` waits, staged, for a new commit. The new commit sits directly on `Add app.py`; the old one is no longer in the history. `git commit --amend -m "Add login page"` gives the same result in one step. Use this only for commits you have not shared with anybody, because it rewrites history.
