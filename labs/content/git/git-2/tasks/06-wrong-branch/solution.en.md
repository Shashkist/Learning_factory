# Solution

```bash
cd ~/project
git log --oneline          # Add search is on main
git switch feature
git merge main             # fast-forward: feature gets Add search
git switch main
git reset --hard HEAD~1    # main goes back to Add app.py
git log --oneline main
git log --oneline feature
```

The order matters. First save the commit to `feature` (a fast-forward `git merge main`, or `git cherry-pick main`, or `git branch -f feature main`), and only then move `main` back with `git reset --hard HEAD~1`. If you run the reset first, the commit is not on any branch and you lose it from `git log`. It is not gone for good: `git reflog` still shows it, and `git branch -f feature HASH` (or a `cherry-pick` of that hash) saves it. But saving first is the safe way, and you need no net at all.
