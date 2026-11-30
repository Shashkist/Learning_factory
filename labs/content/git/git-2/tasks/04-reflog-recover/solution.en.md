# Solution

```bash
cd ~/project
git reflog                 # find the line "commit: Add payment module" and its hash
git reset --hard HASH
git log --oneline
ls pay.py
```

The `reflog` is the local diary of every place `HEAD` has been. A commit that no branch points to is not erased at once: it stays in the object store for a while (weeks, by default), and the `reflog` still names it. `git reset --hard HASH` moves `main` to it and restores the working folder. `git merge HASH` would work as well, since the commit is a descendant of where `main` is now. Remember this when you lose work: do not panic and do not run `git gc`, look at the `reflog` first.
