# Solution

```bash
sqlite3 ~/shop.db 'SELECT SUM(total) FROM orders;' > ~/revenue.txt
cat ~/revenue.txt
```

The answer is 1022.15, and it needs no `JOIN` at all: `orders` already holds the `total` of each order once. If you `JOIN` `orders` to `items`, the rows are multiplied: an order with three items appears three times, so its `total` is counted three times, and the sum becomes 1150.75. The orders without items vanish with an `INNER JOIN`, or stay once with a `LEFT JOIN`, which gives other wrong sums. Before you add up numbers after a `JOIN`, check how many rows each order now has, or sum from the table that holds the number once.
