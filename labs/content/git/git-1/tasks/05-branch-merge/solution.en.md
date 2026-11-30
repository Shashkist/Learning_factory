# Solution

```bash
cd ~/project
git switch -c feature
echo 'def login(): pass' > login.py
git add login.py
git commit -m "Add login"
git switch main
git merge feature
git log --oneline
```

A branch is a movable label on a commit. `git switch -c feature` creates it and moves `HEAD` onto it, so the new commit belongs to `feature` and `main` stays where it was. Back on `main`, `git merge feature` brings the commit in. Because `main` has not moved since `feature` was created, Git only moves the `main` label forward (a fast-forward); if `main` had new commits of its own, Git would create a merge commit instead. Both results are fine. `git log --oneline` on `main` now shows `Add login` on top of the two older commits.
