# Solution

```bash
sqlite3 ~/shop.db 'CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);'
sqlite3 ~/shop.db '.schema suppliers'
```

`CREATE TABLE` makes an empty table. `INTEGER PRIMARY KEY` makes `id` the key that identifies each row. Run the command on `~/shop.db`: a table made in another file, or in memory, is not in the shop's database.
