# Review the code of an assistant

An AI assistant wrote `~/review/median.py` with `median(values)`. Review it, as you would review the code of a teammate, and fix `~/review/median.py`.

What `median` has to do:

- it returns the median of a list of numbers: the middle value of the sorted numbers, and when two numbers share the middle, the mean of those two (`median([1, 2])` is 1.5),
- the list that it gets must stay exactly as it was,
- for an empty list it raises `ValueError`.

Do not trust code only because it looks neat. Run it on a few lists, print the list after the call, and read each line. The check tries lists that are not in this text.

Hint: try a list with an odd number of items, a list with two numbers in the middle, a list that is not in order, and print the list again after the call.
