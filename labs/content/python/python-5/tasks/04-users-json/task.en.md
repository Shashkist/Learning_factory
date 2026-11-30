# CSV to JSON

The file `~/users.csv` lists users, with the columns `name`, `age` and `city`.

Convert it into the file `~/users.json` with a Python script of your own, `~/users.py`.

1. `~/users.json` holds a JSON list with one object for each row of `~/users.csv`, in the same order.
2. Each object has the column names as its keys, for example `{"name": "...", "age": "...", "city": "..."}`, with the cells of that row as the values.
3. The header line is not a user, it only names the keys.
4. Run it from your home folder with `python3 users.py`. The script opens the file by its plain file name, `users.csv`, and not as `/home/student/users.csv`, because the check runs your script again on another `users.csv`: a `users.json` made by hand is not enough.

Hint: `csv.DictReader` gives each row as a dict with the column names as keys, so `list(csv.DictReader(f))` is already the list you need. `json.dump(users, f, indent=2)` writes it to a file. The `age` may stay as text, as the CSV gives it, or become a whole number with `int(...)`.
