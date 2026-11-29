# The big sales

The file `~/sales.csv` lists sales, with the columns `product`, `amount` and `region`.

Create the file `~/big.csv` with the big sales only: the rows whose `amount` is greater than `100`.

1. The first line of `~/big.csv` is the header, exactly as in `~/sales.csv`.
2. After it come the rows with an `amount` greater than `100` (a row with exactly `100` is not greater than `100`), in the same order as in `~/sales.csv`, with every cell as it was.

Hint: read the file with the `csv` module and write it with the same module, so that each row is handled as a row of cells and not as one long piece of text. `csv.DictReader` and `csv.DictWriter` are the easy way. The `amount` is text until you turn it into a number with `float(...)`.
