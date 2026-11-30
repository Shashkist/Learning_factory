# Solution

```bash
sqlite3 ~/shop.db 'UPDATE visitors SET name = TRIM(name), city = TRIM(city);'
sqlite3 ~/shop.db "SELECT id, '[' || name || ']', '[' || city || ']' FROM visitors;"
```

`TRIM(x)` removes spaces from the start and the end of the text only, so `Maya Cohen` keeps its inner space. `REPLACE(x, ' ', '')` would remove every space and turn `Maya Cohen` into `MayaCohen`. Putting brackets around the values in a `SELECT` is a quick way to see spaces at the edges.
