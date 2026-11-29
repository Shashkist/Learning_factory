# The first real error in the log

The orders service had a bad morning. Its log is `~/logs/orders.log`, and every line looks like this: date, time, level, code, and then free text.

Find the first line whose level is `ERROR` (the third column), and write its code (the fourth column) into `~/cause.txt`, only the code, on one line. For example, if the code were `E0000`, the file would hold `E0000`.

Careful: a word in the text of a line is not the same as the level of the line. And the folder has a second log, `~/logs/orders-staging.log`, from another environment: it is not the one you are asked about.
