# Solution

```bash
sqlite3 ~/shop.db "UPDATE products SET price = 30 WHERE name = 'mug';"
sqlite3 ~/shop.db 'SELECT name, price FROM products;'
```

The trap: `UPDATE products SET price = 30;` without a `WHERE` clause changes EVERY row, so all ten products cost 30. The mug looks right, but the rest of the shop is ruined. `WHERE name = 'mug'` limits the change to the one row. Habit: write the `WHERE` first, and run a `SELECT` with the same `WHERE` to see the rows you are about to change.
