# פתרון

מוסיפים את זה מעל שתי השורות האחרונות של `~/app/app.py`:

```python
@app.route("/health")
def health():
    return jsonify({"status": "ok"})
```

מריצים `python3 ~/app/app.py`, ובטרמינל שני `curl -i http://127.0.0.1:5000/health`. הדקורטור `@app.route("/health")` אומר ל-Flask שבקשה ל-`/health` מריצה את הפונקציה שמתחתיו. `jsonify` בונה את התשובה, קובע את הסטטוס `200` ומסמן את הגוף כ-JSON (`Content-Type: application/json`). מחרוזת רגילה הייתה מסומנת כ-HTML.

האפליקציה נשארת בחזית: עוצרים אותה עם Ctrl+C כשמסיימים, או משאירים אותה רצה. נתיב עונה ל-`GET` כברירת מחדל.
