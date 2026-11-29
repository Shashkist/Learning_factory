# How many customers?

The home folder holds an SQLite database, `shop.db`, with made-up data: the tables `customers`, `products` and `orders`. Open it with `sqlite3 ~/shop.db`, look around with `.tables` and `.schema`, and quit with `.quit`.

Find out how many rows the `customers` table has, and write only that number into `~/count.txt`.

Hint: `COUNT(*)` counts rows, and the shell can send the output of a command into a file with `>`.
