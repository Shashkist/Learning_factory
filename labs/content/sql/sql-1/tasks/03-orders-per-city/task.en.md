# Orders per city

An order points to a customer (`customer_id`), and a customer has a `city`. Count how many orders the customers of each city made.

Write into `~/out2.txt` one line per city: the city and its number of orders (in either order). One header line is fine.

Hint: join `orders` to `customers`, then `GROUP BY` the `city` and count the rows of each group.
