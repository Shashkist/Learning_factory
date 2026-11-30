# Solution

Write the script `~/avg.py`:

```python
import csv

with open("sales.csv", newline="") as f:
    amounts = [float(row["amount"]) for row in csv.DictReader(f)]
print(sum(amounts) / len(amounts))
```

Run it from your home folder:

```bash
python3 avg.py > ~/avg.txt
```

The script reads its input by its plain file name, so the check can run it on another file in another folder.

Why the `csv` module and not `line.split(",")`? Open the file with `cat ~/sales.csv` and you will see two things that a simple loop gets wrong:

- One product name is quoted, `"Cable, USB"`, and it holds a comma. A plain split on commas cuts that row into four pieces, so the second piece is not the amount, and the row is lost or counted as zero. `csv.reader` and `csv.DictReader` understand quotes, so the cell stays one cell.
- The file ends with an empty line. A loop over the lines meets it as a row with no amount, and it can crash or be counted as a row. `csv.DictReader` skips empty lines.

`newline=""` is what the `csv` module asks for when you open a file, so that it handles line endings itself. `csv.DictReader` gives every row as a dict, so `row["amount"]` is the amount of the row, as text, and `float(...)` turns it into a number. The average is the sum divided by the number of data rows, and the header is not a data row.
