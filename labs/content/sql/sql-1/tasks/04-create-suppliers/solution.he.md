# פתרון

```bash
sqlite3 ~/shop.db 'CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);'
sqlite3 ~/shop.db '.schema suppliers'
```

`CREATE TABLE` יוצרת טבלה ריקה. `INTEGER PRIMARY KEY` הופכת את `id` למפתח שמזהה כל שורה. מריצים על `~/shop.db`: טבלה שנוצרה בקובץ אחר, או בזיכרון, לא נמצאת במסד של החנות.
