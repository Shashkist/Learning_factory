# פתרון

```bash
sqlite3 ~/shop.db "UPDATE products SET price = 21 WHERE name = 'stapler';"
sqlite3 ~/shop.db "SELECT name, price FROM products WHERE name = 'stapler';"
```

`UPDATE` משנה שורות קיימות. `SET price = 21` אומרת מה לשנות, ו-`WHERE name = 'stapler'` אומרת אילו שורות. גם המזהה עובד: `WHERE id = 3`.
