#!/bin/sh
sqlite3 ~/shop.db "UPDATE products SET price = 21 WHERE name = 'stapler';"
