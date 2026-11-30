#!/bin/sh
sqlite3 ~/shop.db "UPDATE answers SET color = NULLIF(color, ''), comment = NULLIF(comment, '');"
