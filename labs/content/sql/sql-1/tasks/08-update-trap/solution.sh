#!/bin/sh
sqlite3 ~/shop.db "UPDATE products SET price = 30 WHERE name = 'mug';"
