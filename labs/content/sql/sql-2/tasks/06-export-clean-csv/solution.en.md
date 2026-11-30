# Solution

```bash
sqlite3 -header -csv ~/shop.db "SELECT id, TRIM(name) AS name, LOWER(TRIM(email)) AS email, TRIM(city) AS city FROM signups WHERE id IN (SELECT MIN(id) FROM signups GROUP BY LOWER(TRIM(email)));" > ~/clean.csv
cat ~/clean.csv
```

The query uses what you practised in this lab: `TRIM` and `LOWER` clean the values, and `MIN(id)` with `GROUP BY LOWER(TRIM(email))` keeps one row for each person. `-csv` writes comma separated values and puts double quotes around a value that holds a comma, and `-header` writes the column names first. A tool that reads the file then sees 5 clean rows with consistent values.
