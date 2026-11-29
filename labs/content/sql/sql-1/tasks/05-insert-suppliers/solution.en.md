# Solution

```bash
sqlite3 ~/shop.db "INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa'); INSERT INTO suppliers VALUES (2, 'Blue Ink', 'Eilat');"
sqlite3 ~/shop.db 'SELECT * FROM suppliers;'
```

`INSERT INTO ... VALUES` adds one row, with the values in the order of the columns `id`, `name`, `city`. The `sqlite3` command saves each statement by itself; in Python the changes are saved only after `commit()`.
