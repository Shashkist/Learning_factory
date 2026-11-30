#!/bin/sh
sqlite3 ~/shop.db 'CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);'
