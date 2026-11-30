# פתרון

```bash
sqlite3 -header -csv ~/shop.db "SELECT id, TRIM(name) AS name, LOWER(TRIM(email)) AS email, TRIM(city) AS city FROM signups WHERE id IN (SELECT MIN(id) FROM signups GROUP BY LOWER(TRIM(email)));" > ~/clean.csv
cat ~/clean.csv
```

השאילתה משתמשת במה שתרגלתם במעבדה: `TRIM` ו-`LOWER` מנקות את הערכים, ו-`MIN(id)` עם `GROUP BY LOWER(TRIM(email))` שומרת שורה אחת לכל אדם. `-csv` כותב ערכים מופרדים בפסיקים ושם גרשיים כפולים סביב ערך שיש בו פסיק, ו-`-header` כותב קודם את שמות העמודות. כלי שקורא את הקובץ רואה 5 שורות נקיות עם ערכים עקביים.
