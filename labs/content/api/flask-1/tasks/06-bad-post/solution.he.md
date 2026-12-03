# פתרון

```python
@app.route("/items", methods=["POST"])
def add_item():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("name"), str) or not data["name"].strip():
        return jsonify({"error": "name must be a non-empty string"}), 400
    item = {"id": len(ITEMS) + 1, "name": data["name"]}
    ITEMS.append(item)
    return jsonify(item), 201
```

הבדיקה באה קודם ומחזירה מיד, ולכן בבקשה פגומה לא מתווסף כלום ל-`ITEMS`. עם `silent=True`, גוף שהוא לא JSON נותן `None`, ו-`None` הוא לא מילון, ולכן הוא מקבל את אותו `400`. שלוש הבדיקות הן: הגוף הוא אובייקט JSON, `name` הוא מחרוזת (ולכן `123` נכשל), והוא לא ריק (ולכן `""` ורווחים נכשלים). `400 Bad Request` אומר שהלקוח שלח משהו שהשרת לא יכול להשתמש בו, והמפתח `"error"` אומר ללקוח מה לתקן. לענות `200` עם טקסט שגיאה היה מסתיר את הבעיה, כמו שקרה בפריט החסר.
