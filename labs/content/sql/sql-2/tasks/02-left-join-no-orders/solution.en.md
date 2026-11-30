# Solution

```bash
sqlite3 ~/shop.db 'SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;' > ~/no_orders.txt
cat ~/no_orders.txt
```

A `LEFT JOIN` keeps every row of `customers`. When a customer has no order, the columns of `orders` are `NULL`, so `WHERE o.id IS NULL` keeps exactly those customers: `customer-03`, `customer-06` and `customer-08`. Write `IS NULL`, not `= NULL`: a comparison with `NULL` is never true.
