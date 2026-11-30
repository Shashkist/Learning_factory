# Solution

```bash
cd ~/project
git init
git config user.name "Lab Student"
git config user.email "student@example.com"
git add README.md
git commit -m "Add README"
git log
```

`git init` creates the hidden `.git` folder that holds the whole history. `git config` without `--global` writes to `.git/config`, the configuration of this repository only, and every commit takes its author from it. A commit records what is staged, so `git add README.md` comes first; `git commit` alone would say there is nothing to commit. `git log` shows the new commit with its message and its author.
