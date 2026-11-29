#!/bin/sh
sqlite3 ~/shop.db 'SELECT name, price FROM products WHERE price < 50 ORDER BY price;' > ~/out1.txt
