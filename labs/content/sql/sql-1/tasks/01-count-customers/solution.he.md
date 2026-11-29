# פתרון

```bash
sqlite3 ~/shop.db 'SELECT COUNT(*) FROM customers;' > ~/count.txt
cat ~/count.txt
```

`COUNT(*)` סופרת את השורות בטבלה, כאן 12. ה-`>` שולח את התוצאה לקובץ, ולכן בקובץ יש רק את המספר. המסד עצמו לא משתנה: `SELECT` רק קורא.
