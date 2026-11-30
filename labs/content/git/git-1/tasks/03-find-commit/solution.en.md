# Solution

```bash
cd ~/project
git log --oneline
git log --diff-filter=A --oneline -- config.yml
git log --diff-filter=A --format=%h -- config.yml > ~/config-commit.txt
```

`git log -- config.yml` lists the commits that touched that path, and `--diff-filter=A` keeps only the ones where the file was **A**dded, so it prints exactly one commit. Searching the log for the word "config" is a trap: it finds the commit that only mentions the file in its message and misses the real one. `--format=%h` prints only the short hash, which is what the file needs. Check the result with `git show --stat HASH`: it lists `config.yml` as the only file of that commit.
