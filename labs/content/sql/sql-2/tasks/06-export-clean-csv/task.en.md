# Export a clean CSV for an AI tool

An AI tool reads `~/clean.csv`. The table `signups` (`id`, `name`, `email`, `city`) is messy: spaces at the edges, emails in mixed case, one person who signed up twice, an empty city and a name with a comma (`Cohen, Maya`).

Write `~/clean.csv` with the first row `id,name,email,city` and then one row for each person: `name` and `city` trimmed, `email` trimmed and in lower case, and the lowest `id` of a person who is in the table twice (the same email ignoring case and spaces). An empty city is an empty field. A value with a comma must be in double quotes, as in `"Cohen, Maya"`.

You may clean `signups` in place or only export it, but the table must stay in `shop.db`.

Hint: `sqlite3 -header -csv ~/shop.db "SELECT ..."` writes the header and quotes the values for you.
