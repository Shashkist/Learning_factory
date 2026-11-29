# פתרון

```bash
curl -s -X PUT -H 'Content-Type: application/json' -d '{"name": "renamed-mug"}' http://127.0.0.1:5000/items/$(cat ~/item-id.txt)
```

השרת עונה `200 OK` ואת הפריט המעודכן, עם אותו id והשם `renamed-mug`. הכתובת של פריט בודד, `/items/<id>`, קובעת מה משנים; הגוף אומר למה לשנות.

`PUT` ו-`POST` שונים בכוונה. `POST` אל `/items` פירושו "הוסף עוד אחד", והשרת בוחר id חדש ועונה `201 Created`. `PUT` אל `/items/<id>` פירושו "שנה את זה", וה-id נשאר. ל-id שלא קיים `PUT` עונה `404`.

כותרת ה-JSON נחוצה גם כאן, בדיוק כמו ביצירת פריט: בלי `-H 'Content-Type: application/json'` השרת עונה `415` ולא משנה כלום.
