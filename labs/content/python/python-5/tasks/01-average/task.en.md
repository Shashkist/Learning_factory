# Average of a column

The file `~/sales.csv` lists sales, one row per sale, with the columns `product`, `amount` and `region`.

Write the average of the `amount` column into the file `~/avg.txt`, with a Python script of your own, `~/avg.py`.

1. Write the script `~/avg.py`. It reads the file and calculates the average. Do not work it out by hand: the check runs your script again on another `sales.csv`, so a number typed in by hand is not enough.
2. The script opens the file by its plain file name, `sales.csv`, and not as `/home/student/sales.csv`, so that it reads the `sales.csv` of the folder it runs in.
3. Run it from your home folder with `python3 avg.py`. The file `~/avg.txt` holds only the number, for example `12.5`. Two or more decimals are fine.

Hint: the average is the sum of all the amounts divided by the number of rows. Look at the data first with `cat ~/sales.csv`, and read every row with care. Write the result from the script with `open("avg.txt", "w")`, or print it and send it into the file with `python3 avg.py > ~/avg.txt`.
