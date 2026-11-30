# Solution

```bash
sqlite3 ~/shop.db 'DELETE FROM contacts WHERE id NOT IN (SELECT MIN(id) FROM contacts GROUP BY LOWER(TRIM(email)));'
sqlite3 ~/shop.db 'SELECT id, name, email FROM contacts;'
```

`TRIM` removes the spaces at the edges and `LOWER` makes every letter small, so `  omer@example.com ` and `omer@example.com` become the same text. The inner query groups the rows by that clean email and returns the lowest `id` of each group. The `DELETE` removes every other row. Seven rows are left: ids 1, 3, 5, 6, 8, 9 and 11. Grouping by the plain `email` would miss the copies that differ by case or spaces.
