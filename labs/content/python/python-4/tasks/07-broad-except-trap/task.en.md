# The average that says nothing

Your home folder has `~/stats.py`, a small script with a function `average(values)`. It is supposed to print the average of the numbers that you give it on the command line, and the text `no numbers` when you give it none. Run it and see:

`python3 stats.py 2 4 6`

Fix `~/stats.py` so that:

1. `python3 stats.py 2 4 6` prints `4.0`.
2. `python3 stats.py` with no arguments prints `no numbers`.
3. `average(values)` takes a list of numbers and returns their mean as a float, or the text `no numbers` for an empty list.
4. A real mistake does not hide behind a polite answer: `average(["a", "b"])` must fail with an error and must not return `no numbers`.

The script ends with exit code 0 and nothing on stderr, whenever the input is good.

Hint: the check calls `average` with lists that are not in this text, and also with things that are not lists of numbers at all. When something is wrong, the code must say that it is wrong. Do not pass it just because the first example prints something that looks like an answer.
