#!/bin/sh
sqlite3 ~/shop.db 'SELECT COUNT(*) FROM customers;' > ~/count.txt
