# Summarize a log by day

Each line of `~/app.log` looks like `2024-03-05 14:02:11 ERROR could not reach the database`: a date, a time, a level and a message. Write a Python script `~/log_summary.py` that takes the name of the log file and counts the levels per day.

1. `python3 log_summary.py app.log` prints one line per day, such as `2024-03-05 ERROR=2 WARN=0 INFO=7`. The three counters `ERROR`, `WARN` and `INFO` are always shown, zero included, in this order, with one space between.
2. The level is the third word of the line, and it counts only when it is exactly `ERROR`, `WARN` or `INFO`, upper case. `WARNING`, `error` and `DEBUG` do not count, and neither do those words inside the message. Blank and short lines are ignored.
3. The oldest day comes first, whatever the order of the lines in the file. A day with no counted line is not printed.

Hint: `line.split()` splits a line into words, so the date is `parts[0]` and the level is `parts[2]` when there are at least three words. A dictionary can keep the counters of each day, and `sorted(days)` puts the dates in order.
