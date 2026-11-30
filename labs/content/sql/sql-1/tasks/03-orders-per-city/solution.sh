#!/bin/sh
sqlite3 ~/shop.db 'SELECT c.city, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.city;' > ~/out2.txt
