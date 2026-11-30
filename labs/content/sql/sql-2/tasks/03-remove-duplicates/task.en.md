# Remove duplicate contacts

The table `contacts` (`id`, `name`, `email`) has 11 rows, but some people are in it twice: the same `email`, written with different letter case or with spaces at the edges (for example `dana@example.com` and `Dana@Example.com`).

Make `contacts` keep one row per person. Two rows are the same person when their `email` is equal after you ignore the case and the spaces at the edges. Keep the row with the lowest `id` of each person, and delete the others. Do not change the names.

Hint: `LOWER(TRIM(email))` makes the copies equal. `MIN(id)` with `GROUP BY` gives the row to keep.
