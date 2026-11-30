#!/bin/sh
sqlite3 ~/shop.db 'SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;' > ~/no_orders.txt
