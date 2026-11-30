#!/bin/sh
sqlite3 -header -csv ~/shop.db "SELECT id, TRIM(name) AS name, LOWER(TRIM(email)) AS email, TRIM(city) AS city FROM signups WHERE id IN (SELECT MIN(id) FROM signups GROUP BY LOWER(TRIM(email)));" > ~/clean.csv
