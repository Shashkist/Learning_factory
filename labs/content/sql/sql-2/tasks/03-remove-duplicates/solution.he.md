# פתרון

```bash
sqlite3 ~/shop.db 'DELETE FROM contacts WHERE id NOT IN (SELECT MIN(id) FROM contacts GROUP BY LOWER(TRIM(email)));'
sqlite3 ~/shop.db 'SELECT id, name, email FROM contacts;'
```

`TRIM` מסירה את הרווחים בקצוות ו-`LOWER` הופכת כל אות לקטנה, ולכן `  omer@example.com ` ו-`omer@example.com` הופכים לאותו טקסט. השאילתה הפנימית מקבצת את השורות לפי האימייל הנקי ומחזירה את ה-`id` הנמוך ביותר בכל קבוצה. ה-`DELETE` מוחקת כל שורה אחרת. נשארות שבע שורות: 1, 3, 5, 6, 8, 9 ו-11. קיבוץ לפי ה-`email` כמו שהוא היה מחמיץ את ההעתקים שנבדלים באותיות או ברווחים.
