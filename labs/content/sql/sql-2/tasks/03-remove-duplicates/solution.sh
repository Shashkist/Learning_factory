#!/bin/sh
sqlite3 ~/shop.db 'DELETE FROM contacts WHERE id NOT IN (SELECT MIN(id) FROM contacts GROUP BY LOWER(TRIM(email)));'
