# Trim the spaces

In the table `visitors` (`id`, `name`, `city`), some values have spaces at the start or at the end, for example `  Dana ` instead of `Dana`. For the database these are different texts, so a `GROUP BY city` or a join would split `Haifa` and `Haifa `.

Remove the spaces at both ends of `name` and `city` in every row. The spaces inside a name stay: `Lior Peretz` and `Maya Cohen` keep their space. Keep all 8 rows.

Hint: `TRIM(x)` removes the spaces from both ends, and not from the inside.
