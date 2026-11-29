# פתרון

```bash
cat > ~/basket.py <<'EOF'
def add_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items
EOF
python3 -c 'import basket; print(basket.add_item("a")); print(basket.add_item("b"))'
```

המלכודת: עם `def add_item(item, items=[])` הטבעי, הקריאה השנייה מדפיסה `["a", "b"]` ולא `["b"]`. ערך ברירת מחדל נוצר פעם אחת, כש-Python מריץ את שורת ה-`def`, ולא מחדש בכל קריאה. לכן הרשימה הריקה ב-`items=[]` היא רשימה אחת ויחידה שכל קריאה בלי `items` חולקת. רשימה היא mutable, ‏`items.append(item)` משנה את הרשימה המשותפת הזאת, והשינויים מצטברים בין קריאות.

התיקון הוא `items=None`: את `None` אי אפשר לשנות, וה-`if items is None: items = []` יוצר רשימה חדשה לגמרי בתוך הפונקציה, בכל קריאה. משתמשים בערך ברירת מחדל שאי אפשר לשנות (`None`, מספר, string, tuple) ובונים את הערך שאפשר לשנות בתוך הפונקציה.
