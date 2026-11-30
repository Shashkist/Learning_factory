# Solution

```bash
sqlite3 ~/shop.db "UPDATE answers SET color = NULLIF(color, ''), comment = NULLIF(comment, '');"
sqlite3 ~/shop.db 'SELECT id, color IS NULL, comment IS NULL FROM answers;'
```

`NULLIF(x, '')` returns `NULL` when `x` equals the empty string and `x` itself otherwise, so the `UPDATE` only changes the empty values; the real values and the existing `NULL` stay. An empty string is a value, `NULL` is the absence of a value, and `COUNT(color)` or `IS NULL` treat them differently. The text `'NULL'` or a space is not `NULL` either.
