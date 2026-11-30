# Count the warnings

The file `~/log.txt` is the log of a small service. Each line has a time, a level (`INFO`, `WARN`, `WARNING`, `ERROR`) and a message.

Write into the file `~/warn-count.txt` how many lines of `~/log.txt` contain the text `WARN`, with a Python script of your own, `~/warn_count.py`.

1. Use Python to read the log and count the lines. Do not count by hand.
2. The text `WARN` is written in capital letters. Count lines, not occurrences: a line is counted once, however many times it contains `WARN`.
3. The file `~/warn-count.txt` holds only the number, for example `7`.
4. Run it from your home folder with `python3 warn_count.py`. The script opens the file by its plain file name, `log.txt`, and not as `/home/student/log.txt`, because the check runs your script again on another `log.txt`: a `warn-count.txt` made by hand is not enough.

Hint: `"WARN" in line` is `True` when the line contains the text. A `for line in f:` loop gives the lines of an open file one by one. Send the result into the file with `python3 warn_count.py > ~/warn-count.txt`, or write it from the script with `open("warn-count.txt", "w")`.
