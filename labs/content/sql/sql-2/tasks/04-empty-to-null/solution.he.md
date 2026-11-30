# פתרון

```bash
sqlite3 ~/shop.db "UPDATE answers SET color = NULLIF(color, ''), comment = NULLIF(comment, '');"
sqlite3 ~/shop.db 'SELECT id, color IS NULL, comment IS NULL FROM answers;'
```

`NULLIF(x, '')` מחזירה `NULL` כש-`x` שווה למחרוזת הריקה, ואת `x` עצמו אחרת, ולכן ה-`UPDATE` משנה רק את הערכים הריקים; הערכים האמיתיים וה-`NULL` שכבר קיים נשארים. מחרוזת ריקה היא ערך, ו-`NULL` הוא היעדר ערך, ו-`COUNT(color)` או `IS NULL` מתייחסים אליהם אחרת. גם הטקסט `'NULL'` או רווח אינם `NULL`.
