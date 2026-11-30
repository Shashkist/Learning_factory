# פתרון

```bash
sqlite3 ~/shop.db 'UPDATE visitors SET name = TRIM(name), city = TRIM(city);'
sqlite3 ~/shop.db "SELECT id, '[' || name || ']', '[' || city || ']' FROM visitors;"
```

`TRIM(x)` מסירה רווחים רק מתחילת הטקסט ומסופו, ולכן ב-`Maya Cohen` הרווח הפנימי נשאר. `REPLACE(x, ' ', '')` הייתה מסירה כל רווח והופכת את `Maya Cohen` ל-`MayaCohen`. סוגריים מרובעים סביב הערכים ב-`SELECT` הם דרך מהירה לראות רווחים בקצוות.
