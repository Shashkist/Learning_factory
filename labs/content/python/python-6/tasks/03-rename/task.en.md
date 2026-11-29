# A date in front of every text file

The folder `~/documents` holds notes. Write a Python script `~/rename.py` that takes a folder name and puts the date of the last change in front of the name of every text file.

1. `python3 rename.py documents` renames every file in `documents` whose name ends in `.txt`. A file `notes.txt` that was last changed on 5 March 2024 becomes `2024-03-05_notes.txt`.
2. The new name is the modification date as `YYYY-MM-DD`, an underscore, and the old name. The content stays the same.
3. Only the files directly inside the folder whose name ends in lowercase `.txt` change. Everything else stays as it is: other extensions (`data.csv`, `notes.txt.bak`), files with no extension, folders (even a folder named like `archive.txt`) and anything inside sub-folders.

Hint: `os.path.getmtime(path)` gives the modification time in seconds, and `time.strftime("%Y-%m-%d", time.localtime(seconds))` turns it into the date text. `name.endswith(".txt")` checks the end of a name, and `os.rename(old, new)` renames the file.
