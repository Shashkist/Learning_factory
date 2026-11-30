# Solution

Write the script `~/big.py`:

```python
import csv

with open("sales.csv", newline="") as src, open("big.csv", "w", newline="") as out:
    reader = csv.DictReader(src)
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames)
    writer.writeheader()
    for row in reader:
        if float(row["amount"]) > 100:
            writer.writerow(row)
```

Run it from your home folder:

```bash
python3 big.py
cat ~/big.csv
```

The script reads its input by its plain file name, so the check can run it on another file in another folder.

`csv.DictReader` reads the header and gives each row as a dict. `csv.DictWriter` with `fieldnames=reader.fieldnames` writes the same columns, `writeheader()` writes the header line, and `writerow(row)` writes a row. The writer adds the quotes by itself where a cell needs them, such as the product name that has a comma in it, so the file stays a valid CSV file.

The test is `> 100`, not `>= 100`: a row with exactly `100` stays out. The comparison needs a number, so `float(row["amount"])`, because the text `"99.99"` and the text `"100.00"` are compared letter by letter, not by value. `newline=""` goes on both `open` calls, as the `csv` module asks.
