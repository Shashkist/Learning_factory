# פתרון

```bash
python3 -c '
import json

with open("config.json") as f:
    data = json.load(f)
data["debug"] = False
with open("config.json", "w") as f:
    json.dump(data, f, indent=2)
'
cat ~/config.json
```

`json.load(f)` הופך את טקסט ה-JSON לאובייקטים של Python: אובייקט הופך ל-dict, רשימה נשארת רשימה, ו-`true` הופך ל-`True`. `data["debug"] = False` משנה מפתח אחד ומשאיר את כל השאר כמו שהיה, ולכן זה טוב יותר מהחלפת טקסט של `true` ב-`false`: החלפה כזאת הייתה משנה גם את ה-`true` השני. `json.dump(data, f, indent=2)` הופך את האובייקטים של Python בחזרה לטקסט JSON, ו-`indent=2` פורס אותו על פני הרבה שורות.

קודם קוראים ואחר כך כותבים. ה-`with` הראשון סוגר את הקובץ כשהוא נגמר, ורק אז הקובץ נפתח עם `"w"`, שמרוקן אותו. אם עושים את שניהם בצעד אחד, `open("config.json", "w")` לפני `json.load`, מקבלים קובץ ריק ואין מה לקרוא.
