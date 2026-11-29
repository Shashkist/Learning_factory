# פתרון

```bash
cat > ~/team.py <<'EOS'
class Team:
    def __init__(self):
        self.members = []

    def add(self, member):
        self.members.append(member)
EOS
cd ~ && python3 -c "from team import Team; a = Team(); b = Team(); a.add('dana'); b.add('omer'); print(a.members, b.members)"
```

המלכודת היא הניסיון הראשון הטבעי:

```python
class Team:
    members = []

    def add(self, member):
        self.members.append(member)
```

כש-`members = []` כתוב בגוף ה-class, הרשימה נוצרת פעם אחת, כש-Python מריץ את הפקודה `class`. היא שייכת ל-class, ולכן כל `Team` מוצא את אותה רשימה אחת דרך `self.members`. הרשימה משותפת: `red.add("dana")` מוסיף לרשימה האחת הזאת, ו-`blue.members` מראה `['dana']` למרות שאף אחד לא הוסיף כלום ל-`blue`. אפשר לשנות רשימה במקום, ו-`append` משנה את הרשימה המשותפת במקום לתת לקבוצה רשימה חדשה.

התיקון הוא `self.members = []` בתוך `__init__`. ‏`__init__` רץ פעם אחת לכל `Team` חדש, ולכן כל קבוצה מקבלת רשימה ריקה חדשה לגמרי, שנשמרת על הקבוצה הזאת (`self`). אותה טעות מופיעה גם כ-default argument, ‏`def __init__(self, members=[])`, כי גם ערך ברירת מחדל נוצר רק פעם אחת. מה שמתאר את כל האובייקטים של ה-class (כמו מונה) כותבים בגוף ה-class, ומה שייך לאובייקט אחד יוצרים ב-`__init__`.
