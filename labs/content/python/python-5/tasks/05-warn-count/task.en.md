# Count the warnings

The file `~/log.txt` is the log of a small service. Each line has a time, a level (`INFO`, `WARN`, `WARNING`, `ERROR`) and a message.

Write into the file `~/warn-count.txt` how many lines of `~/log.txt` contain the text `WARN`.

1. Use Python to read the log and count the lines. Do not count by hand.
2. The text `WARN` is written in capital letters. Count lines, not occurrences: a line is counted once, however many times it contains `WARN`.
3. The file `~/warn-count.txt` holds only the number, for example `7`.

Hint: `"WARN" in line` is `True` when the line contains the text. A `for line in f:` loop gives the lines of an open file one by one. Send the result into the file with `python3 myscript.py > ~/warn-count.txt`, or write it from the script with `open("warn-count.txt", "w")`.
