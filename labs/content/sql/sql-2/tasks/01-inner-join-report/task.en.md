# Report: customers and their orders

The database `~/shop.db` has the tables `customers` (`id`, `name`, `city`) and `orders` (`id`, `customer_id`, `total`). Every order points to its customer: `orders.customer_id` is the `id` of a row in `customers`.

Build a report with an `INNER JOIN` of `customers` and `orders`: for every order, the `name` of the customer and the `total` of the order. Write it into `~/report.txt`: one line for each order (10 lines), the name and the total in either order. One header line is fine.

Do not change the data in `shop.db`.

Hint: `SELECT c.name, o.total FROM customers c INNER JOIN orders o ON ...`, and send the output to the file with `>`.
