# Sort a messy folder

The folder `~/downloads` is a mess. Write a Python script `~/organize.py` that takes the name of a folder and sorts the files in it.

1. `python3 organize.py downloads` moves every file in `downloads` into a sub-folder named after its extension, the text after the last dot, case kept: `report.pdf` goes to `pdf` and `backup.tar.gz` goes to `gz`. Create the sub-folder when it is needed.
2. A file with no dot in its name has no extension. It goes to a folder called `other`.
3. Move the files, do not copy them. Folders that are already inside stay where they are.
4. The folder comes from the command line: the check runs your script on other folders too, not only on `downloads`.

Hint: `os.listdir(folder)` lists the names, `os.path.isfile(path)` tells a file from a folder, `os.makedirs(path, exist_ok=True)` creates a folder and `os.rename(old, new)` moves a file. `name.split(".")[1]` is not enough: what does it give for a name with no dot, and for a name with two dots?
