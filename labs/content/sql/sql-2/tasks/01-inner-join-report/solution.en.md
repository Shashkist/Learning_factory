# Solution

```bash
sqlite3 ~/shop.db 'SELECT c.name, o.total FROM customers c INNER JOIN orders o ON o.customer_id = c.id;' > ~/report.txt
cat ~/report.txt
```

`INNER JOIN` pairs each order with the customer whose `id` equals `customer_id`, so every result row holds one order with its customer's name. Orders with no matching customer, and customers with no orders, do not appear. Here every order has a customer, so you get 10 lines. Without the `ON` condition, every customer is paired with every order (80 rows).
