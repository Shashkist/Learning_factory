# פתרון

```python
@app.route("/items/<int:item_id>")
def get_item(item_id):
    for item in ITEMS:
        if item["id"] == item_id:
            return jsonify(item)
    return jsonify({"error": "item not found"}), 404
```

החלק שרוב הגרסאות הראשונות טועות בו הוא השורה האחרונה. `return jsonify({"error": "item not found"})` נראה נכון: הגוף אומר שהפריט חסר. אבל Flask נותן לו את סטטוס ברירת המחדל `200 OK`, ו-`200` אומר לכל לקוח שהבקשה הצליחה. תוכנה שקוראת ל-API שלכם בודקת את קוד הסטטוס ולא את המילים בגוף, ולכן היא תתייחס לטקסט השגיאה כאל פריט אמיתי. ה-`, 404` בסוף קובע את הסטטוס `404 Not Found`, ועכשיו הסטטוס והגוף אומרים את אותו דבר.

השוו בין השניים עם `curl -i http://127.0.0.1:5000/items/777`: הסתכלו על השורה הראשונה, `HTTP/1.1 404 NOT FOUND` מול `HTTP/1.1 200 OK`. החלק `<int:item_id>` גורם ל-Flask להפוך את המספר שבכתובת למספר שלם בפייתון; ל-`/items/abc` אין נתיב כזה, ו-Flask עונה `404` בעצמו.
