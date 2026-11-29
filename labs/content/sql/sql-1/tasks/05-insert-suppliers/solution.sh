#!/bin/sh
sqlite3 ~/shop.db "INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa'); INSERT INTO suppliers VALUES (2, 'Blue Ink', 'Eilat');"
