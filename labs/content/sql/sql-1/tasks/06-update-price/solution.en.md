# Solution

```bash
sqlite3 ~/shop.db "UPDATE products SET price = 21 WHERE name = 'stapler';"
sqlite3 ~/shop.db "SELECT name, price FROM products WHERE name = 'stapler';"
```

`UPDATE` changes existing rows. `SET price = 21` says what to change, and `WHERE name = 'stapler'` says which rows. The id works too: `WHERE id = 3`.
