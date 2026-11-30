# Solution

```bash
cd ~/project
git diff
git diff -U0 -- settings.conf | grep '^+[^+]' | cut -c2- > ~/changed-line.txt
cat ~/changed-line.txt
```

`git diff` compares the working folder with the last commit. The line that starts with `-` is how the line looked in the commit and the line that starts with `+` is how it looks now. The answer is the `+` line without the sign. You can copy it by hand into the file, or let `grep '^+[^+]'` pick the line that starts with one plus (the `[^+]` skips the `+++` header line) and `cut -c2-` drop the first character. The change must stay uncommitted: a `git commit -a` or a `git checkout -- settings.conf` would remove it from the diff.
