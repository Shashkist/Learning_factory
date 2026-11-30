#!/bin/sh
sqlite3 ~/shop.db 'UPDATE visitors SET name = TRIM(name), city = TRIM(city);'
