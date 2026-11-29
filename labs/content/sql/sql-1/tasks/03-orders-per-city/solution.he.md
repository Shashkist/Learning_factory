# פתרון

```bash
sqlite3 ~/shop.db 'SELECT c.city, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id GROUP BY c.city;' > ~/out2.txt
cat ~/out2.txt
```

ה-`JOIN` מצמיד לכל הזמנה את הלקוח שלה, וכך לכל שורה יש עיר. `GROUP BY c.city` יוצרת קבוצה אחת לכל עיר, ו-`COUNT(*)` סופרת את השורות (ההזמנות) בכל קבוצה. קיבוץ של `customers` בלבד היה סופר לקוחות ולא הזמנות.
