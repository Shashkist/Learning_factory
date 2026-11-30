# פתרון

```bash
sqlite3 ~/shop.db 'SELECT c.name, o.total FROM customers c INNER JOIN orders o ON o.customer_id = c.id;' > ~/report.txt
cat ~/report.txt
```

`INNER JOIN` מצמיד לכל הזמנה את הלקוח ש-`id` שלו שווה ל-`customer_id`, ולכן בכל שורה בתוצאה יש הזמנה אחת עם שם הלקוח שלה. הזמנות בלי לקוח מתאים, ולקוחות בלי הזמנות, לא מופיעים. כאן לכל הזמנה יש לקוח, ולכן מתקבלות 10 שורות. בלי תנאי ה-`ON` כל לקוח מוצמד לכל הזמנה (80 שורות).
