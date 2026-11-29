# Solution

```bash
cd ~/project
echo '*.log' > .gitignore
git rm --cached app.log
git add .gitignore
git commit -m "Ignore log files"
git show --stat
```

The trap: `.gitignore` only affects files Git is not tracking yet. `app.log` was already staged with `git add`, so it is in the index, and Git keeps tracking it whatever `.gitignore` says. Committing `.gitignore` alone would commit `app.log` too. `git rm --cached app.log` removes the file from the index only and leaves it on the disk; after that the `*.log` rule keeps it out, and `git status` no longer lists it. If you already committed it by mistake, run `git rm --cached app.log` and then `git commit --amend -m "Ignore log files"`. Plain `git rm app.log` would delete the file from the disk as well, which is not what you want here.
