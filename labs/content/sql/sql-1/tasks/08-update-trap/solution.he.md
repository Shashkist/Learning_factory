# פתרון

```bash
sqlite3 ~/shop.db "UPDATE products SET price = 30 WHERE name = 'mug';"
sqlite3 ~/shop.db 'SELECT name, price FROM products;'
```

המלכודת: `UPDATE products SET price = 30;` בלי תנאי `WHERE` משנה את כל השורות, ולכן כל עשרת המוצרים עולים 30. הכוס נראית נכון, אבל שאר החנות נהרסה. `WHERE name = 'mug'` מגבילה את השינוי לשורה אחת. הרגל טוב: כותבים קודם את ה-`WHERE`, ומריצים `SELECT` עם אותו `WHERE` כדי לראות את השורות שעומדות להשתנות.
