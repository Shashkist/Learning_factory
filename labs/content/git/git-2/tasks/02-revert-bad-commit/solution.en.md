# Solution

```bash
cd ~/project
git log --oneline          # find the short hash of "Enable debug mode"
git revert HASH            # save the proposed message
git log --oneline
```

`git revert` does not delete anything. It adds a new commit whose change is the opposite of the bad commit, so `app.py` gets its old content back and `tests.py` stays. The history only grows, which is why `revert` is the safe way to undo a commit that other people may already have. A hand-made commit that restores the exact old `app.py` would also be accepted, but `git revert` does it for you without typos.
