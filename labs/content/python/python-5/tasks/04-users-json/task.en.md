# CSV to JSON

The file `~/users.csv` lists users, with the columns `name`, `age` and `city`.

Convert it into the file `~/users.json`.

1. `~/users.json` holds a JSON list with one object for each row of `~/users.csv`, in the same order.
2. Each object has the column names as its keys, for example `{"name": "...", "age": "...", "city": "..."}`, with the cells of that row as the values.
3. The header line is not a user, it only names the keys.

Hint: `csv.DictReader` gives each row as a dict with the column names as keys, so `list(csv.DictReader(f))` is already the list you need. `json.dump(users, f, indent=2)` writes it to a file. The `age` may stay as text, as the CSV gives it, or become a whole number with `int(...)`.
