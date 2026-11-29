# פתרון

```bash
python3 -c '
import csv
import json

with open("users.csv", newline="") as f:
    users = list(csv.DictReader(f))
with open("users.json", "w") as f:
    json.dump(users, f, indent=2)
'
cat ~/users.json
```

`csv.DictReader` קורא את שורת הכותרת פעם אחת ואז נותן כל שורה כ-dict שהמפתחות שלו הם שמות העמודות, ולכן `list(...)` שלו היא רשימה של dicts, וזה בדיוק הצורה של רשימת JSON של אובייקטים. `json.dump` כותב אותה לקובץ, ו-`indent=2` הופך אותה לקריאה.

כל ערך הוא טקסט, כי בקובץ CSV אין טיפוסים: `"29"` הוא הטקסט של הגיל. אם רוצים מספר אמיתי, ממירים אותו, למשל `user["age"] = int(user["age"])` לכל משתמש, לפני `json.dump`. שתי הצורות מתקבלות כאן.

רשימה של רשימות, רשימת תאים לכל שורה, היא צורה אחרת: היא מאבדת את שמות העמודות. ואל תכניסו את שורת הכותרת לרשימה כאילו היא משתמש.
