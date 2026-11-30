# Total revenue

The table `orders` holds the `total` of each order, and the table `items` holds the products of each order (`order_id` points to an order).

A colleague wrote this query for the total value of all the orders:

```sql
SELECT SUM(o.total) FROM orders o JOIN items i ON i.order_id = o.id;
```

Use it, or write your own, to get the total value of all the orders. Write only that number into `~/revenue.txt`.

Do not change the data in `shop.db`. The check compares the number with the real total, to the cent.
