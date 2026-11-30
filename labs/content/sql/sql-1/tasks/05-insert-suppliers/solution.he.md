# פתרון

```bash
sqlite3 ~/shop.db "INSERT INTO suppliers VALUES (1, 'Gal Paper', 'Haifa'); INSERT INTO suppliers VALUES (2, 'Blue Ink', 'Eilat');"
sqlite3 ~/shop.db 'SELECT * FROM suppliers;'
```

`INSERT INTO ... VALUES` מוסיפה שורה אחת, עם הערכים לפי סדר העמודות `id`, `name`, `city`. הפקודה `sqlite3` שומרת כל משפט בעצמה; ב-Python השינויים נשמרים רק אחרי `commit()`.
