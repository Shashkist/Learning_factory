# Clean up old files, safely

Old files pile up in `~/scratch`. Write a Python script `~/cleanup.py` that deletes the old ones, and that can show what it would do before it does it.

1. `python3 cleanup.py --days 7 --dry-run scratch` deletes nothing and changes nothing. It may print what it would delete.
2. `python3 cleanup.py --days 7 scratch` deletes every file under `scratch`, at every level of sub-folders, that was last changed MORE than 7 days ago, that is 7 times 86400 seconds before now. A file a little younger than that stays, a file a little older goes. A file with no extension is a file like any other.
3. It never removes a folder, not even an empty or an old one, and it never touches a younger file.
4. `--dry-run` and `--days N` may come in either order. The folder is the last argument, and the number of days is not always 7.

Hint: `sys.argv` is the list of arguments, `"--dry-run" in sys.argv` tells whether the flag is there, and the number comes right after `--days`, as text, so use `int()`. `time.time() - days * 86400` is the oldest time that stays, `os.path.getmtime(path)` is the modification time, `os.walk` goes through the levels and `os.remove(path)` deletes a file. Run the dry run first and read what it says.
