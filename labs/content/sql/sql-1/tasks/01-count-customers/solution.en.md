# Solution

```bash
sqlite3 ~/shop.db 'SELECT COUNT(*) FROM customers;' > ~/count.txt
cat ~/count.txt
```

`COUNT(*)` counts the rows of the table, here 12. The `>` sends the result into the file, so the file holds only the number. The database itself is not changed: `SELECT` only reads.
