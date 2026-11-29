# Sum with a loop

Write the sum of all whole numbers from 1 to 100 (including 100) into the file `~/sum.txt`.

1. Do not add the numbers by hand: let a `for` loop do the work and add them up in a variable.
2. The file holds only the number.

Hint: `for i in range(1, 101):` gives `i` the values one by one, and `total += i` adds each one to `total`. Print `total` and send the output to the file, for example with `python3 ~/sum.py > ~/sum.txt` or `python3 -c "..." > ~/sum.txt`.
