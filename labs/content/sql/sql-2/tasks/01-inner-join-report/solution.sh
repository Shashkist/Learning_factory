#!/bin/sh
sqlite3 ~/shop.db 'SELECT c.name, o.total FROM customers c INNER JOIN orders o ON o.customer_id = c.id;' > ~/report.txt
