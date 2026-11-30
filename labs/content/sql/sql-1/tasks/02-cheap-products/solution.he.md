# פתרון

```bash
sqlite3 ~/shop.db 'SELECT name, price FROM products WHERE price < 50 ORDER BY price;' > ~/out1.txt
cat ~/out1.txt
```

`WHERE price < 50` משאירה את המוצרים שעולים פחות מ-50 (המנורה עולה בדיוק 50, ולכן היא לא בפנים). `ORDER BY price` ממיינת מהזול ביותר, כי עולה הוא ברירת המחדל.
