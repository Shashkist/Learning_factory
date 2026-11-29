# A config file that may be missing

Your home folder has a small settings file, `~/app.conf`, with a few `key=value` lines. Write a Python script `~/read_config.py` that takes a file name on the command line and shows the first line of that file.

1. `python3 read_config.py app.conf` prints the first line of `app.conf`, without the newline at its end.
2. When the file does not exist, for example `python3 read_config.py missing.conf`, the script prints exactly `missing config` and nothing else, with no traceback.
3. In both cases the script ends normally, with exit code 0, and writes nothing to stderr.

The script must work for any file name, not only for `app.conf`.

Try it from your home folder: `python3 read_config.py app.conf` and then `python3 read_config.py missing.conf`

Hint: opening a file that is not there makes Python raise `FileNotFoundError`. Handle that one error with `try` and `except`, and let the script finish normally.
