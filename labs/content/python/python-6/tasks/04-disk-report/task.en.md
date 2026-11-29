# The five biggest files

Which files take the most space? Write a Python script `~/disk_report.py` that takes a folder name and prints the five biggest files anywhere under it.

1. `python3 disk_report.py data` prints five lines, one file per line, the biggest first.
2. Each line is the size in bytes, a space, and the path of the file relative to the folder, with `/` between the parts: `55432 song.mp3` or `22117 photos/trip.png`.
3. Look at every level of sub-folders. Folders themselves are never listed, only files.
4. Print the lines, do not write them to a file.

Hint: `os.walk(folder)` gives a folder, its sub-folders and its files for every level. `os.path.getsize(path)` gives the size in bytes and `os.path.relpath(path, folder)` gives the path relative to the folder. A list of `(size, path)` pairs sorts by size with `sort(reverse=True)`, and `[:5]` keeps the first five.
