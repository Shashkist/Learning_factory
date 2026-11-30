# Recover a commit lost to a hard reset

`~/project` is a repository on `main`. It had a commit `Add payment module` that added `pay.py`, but it was lost with `git reset --hard`: `main` now ends at `Add app.py` and no branch points to the payment commit.

Bring the commit back: `main` must again end at `Add payment module`, with `pay.py` in the working folder.

Hint: Git remembers where `HEAD` was. `git reflog` lists it, newest first, with short hashes. Then move `main` back to that hash.
