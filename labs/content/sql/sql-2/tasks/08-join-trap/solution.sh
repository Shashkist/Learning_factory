#!/bin/sh
sqlite3 ~/shop.db 'SELECT SUM(total) FROM orders;' > ~/revenue.txt
