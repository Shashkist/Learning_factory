# Solution

```bash
cd ~/project
git stash
git switch hotfix
sed -i 's/Helo/Hello/' README.md
git commit -am "Fix typo"
git switch main
git stash pop
git stash list             # empty
```

`git stash` saves your uncommitted changes and gives you a clean working folder, so the switch is allowed. The fix is committed on `hotfix`, where it belongs, and `main` stays as it was. `git stash pop` applies the saved changes on `main` and drops the stash entry; `git stash apply` would keep the entry, and then you would have to run `git stash drop`.
