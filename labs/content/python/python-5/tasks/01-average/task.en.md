# Average of a column

The file `~/sales.csv` lists sales, one row per sale, with the columns `product`, `amount` and `region`.

Write the average of the `amount` column into the file `~/avg.txt`.

1. Use Python (a script of your own, or `python3 -c "..."`) to read the file and calculate the average. Do not work it out by hand.
2. The file `~/avg.txt` holds only the number, for example `12.5`. Two or more decimals are fine.

Hint: the average is the sum of all the amounts divided by the number of rows. Look at the data first with `cat ~/sales.csv`, and read every row with care. Send the result into the file with `python3 myscript.py > ~/avg.txt`, or write it from the script with `open("avg.txt", "w")`.
