# Customers with no orders

Some customers in `customers` never ordered anything. Find them with a `LEFT JOIN` of `customers` to `orders`: a `LEFT JOIN` keeps every customer, and the columns of `orders` are `NULL` when there is no matching order.

Write the `name` of each customer that has no order into `~/no_orders.txt`, one per line. Other columns on the line (the `id`, the `city`) are fine, and so is one header line.

Do not change the data in `shop.db`.

Hint: after the `LEFT JOIN`, keep only the rows where a column of `orders` `IS NULL`.
