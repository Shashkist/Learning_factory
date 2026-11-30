# יוצרים פריט עם POST

הוסיפו נתיב עבור `POST /items`. הלקוח שולח גוף JSON כמו `{"name": "tea"}`. הנתיב יוצר פריט חדש עם `id` חדש שהוא מספר שלם ושאין לאף פריט אחר, שומר אותו ב-`ITEMS`, ועונה את הפריט החדש כ-JSON עם הסטטוס `201` (Created).

1. הוסיפו את הנתיב ל-`~/app/app.py`. נתיב מקבל רק GET אלא אם כותבים `methods=["POST"]`.
2. הריצו את האפליקציה ונסו מטרמינל שני:
   `curl -i -X POST -H 'Content-Type: application/json' -d '{"name": "tea"}' http://127.0.0.1:5000/items`
3. בקשו שוב `GET /items`: הפריט החדש חייב להיות ברשימה.

רמז: `request.get_json()` קורא את גוף ה-JSON, ו-`return jsonify(item), 201` קובע את הסטטוס.
