# Solution

Write the script `~/users.py`:

```python
import csv
import json

with open("users.csv", newline="") as f:
    users = list(csv.DictReader(f))
with open("users.json", "w") as f:
    json.dump(users, f, indent=2)
```

Run it from your home folder:

```bash
python3 users.py
cat ~/users.json
```

The script reads its input by its plain file name, so the check can run it on another file in another folder.

`csv.DictReader` reads the header line once and then gives every row as a dict whose keys are the column names, so `list(...)` of it is a list of dicts, which is exactly the shape of a JSON list of objects. `json.dump` writes it to the file, and `indent=2` makes it easy to read.

Every value is text, because a CSV file has no types: `"29"` is the text of the age. If you want a real number, convert it, for example `user["age"] = int(user["age"])` for each user, before `json.dump`. Both forms are accepted here.

A list of lists, one list of cells for each row, is a different shape: it loses the column names. And do not put the header row in the list as if it were a user.
