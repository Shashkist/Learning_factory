# Read the diff

In `~/project`, someone changed one line of `settings.conf` and did not commit it. Find out which line it is now.

1. Use Git to see the change in `settings.conf`.
2. Write the **new** line, the one that starts with `+` in the diff, without the `+`, into the file `~/changed-line.txt`. Only that line, nothing else.
3. Leave the change alone: do not commit it and do not undo it.

Hint: `git diff` shows the changes that are not committed yet. A line that starts with `-` is the old text and a line that starts with `+` is the new text.
