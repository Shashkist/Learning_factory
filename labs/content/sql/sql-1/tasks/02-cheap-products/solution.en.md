# Solution

```bash
sqlite3 ~/shop.db 'SELECT name, price FROM products WHERE price < 50 ORDER BY price;' > ~/out1.txt
cat ~/out1.txt
```

`WHERE price < 50` keeps the products that cost less than 50 (the lamp costs exactly 50, so it is out). `ORDER BY price` sorts them from the cheapest, because ascending is the default.
