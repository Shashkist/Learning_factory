# Stash your work, fix a typo on another branch, come back

`~/project` is a repository on `main`. In `todo.txt` you have an uncommitted third line. A branch `hotfix` also changed `todo.txt`, so `git switch hotfix` is refused while your work is in the way.

1. Put your uncommitted work aside.
2. Switch to `hotfix`. In `README.md` fix the typo `Helo` to `Hello`, and commit with the message `Fix typo`.
3. Switch back to `main` and bring your work back.

At the end `main` is unchanged, `todo.txt` has your third line again, and nothing is left in the stash.

Hint: `git stash` puts the changes away and `git stash pop` brings them back and removes the entry. `git stash list` shows what is waiting.
