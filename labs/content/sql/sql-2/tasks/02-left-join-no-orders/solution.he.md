# פתרון

```bash
sqlite3 ~/shop.db 'SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;' > ~/no_orders.txt
cat ~/no_orders.txt
```

`LEFT JOIN` שומר כל שורה של `customers`. כשללקוח אין הזמנה, העמודות של `orders` הן `NULL`, ולכן `WHERE o.id IS NULL` משאיר בדיוק את הלקוחות האלה: `customer-03`, `customer-06` ו-`customer-08`. כותבים `IS NULL` ולא `= NULL`: השוואה ל-`NULL` אף פעם לא נכונה.
