# Solution

```bash
sqlite3 ~/shop.db 'SELECT c.city, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.city;' > ~/out2.txt
cat ~/out2.txt
```

The `JOIN` pairs every order with its customer, so each row knows its city. `GROUP BY c.city` makes one group for each city, and `COUNT(*)` counts the rows (orders) of each group. Grouping `customers` alone would count customers, not orders.
