# Solution

```bash
cd ~/project
git merge feature          # CONFLICT in notes.txt
nano notes.txt             # keep both status lines, delete the <<<<<<<, ======= and >>>>>>> lines
git add notes.txt
git commit                 # accept the proposed message
git log --oneline --graph
```

The file after the fix has four lines: `title: Team notes`, the `status:` line from `main`, the `status:` line from `feature`, and `footer: end`. A conflict means that both branches changed the same lines, so Git cannot choose. Git writes both versions between markers and waits for you. Editing the file is the resolution; `git add` tells Git the conflict is solved; `git commit` creates the merge commit with two parents. If you get lost, `git merge --abort` returns to the state before the merge.
