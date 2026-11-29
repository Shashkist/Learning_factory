# פתרון

```bash
cat > ~/organize.py <<'EOF'
import os
import sys

folder = sys.argv[1]
for name in os.listdir(folder):
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        continue
    if "." in name:
        ext = name.rsplit(".", 1)[1]
    else:
        ext = "other"
    os.makedirs(os.path.join(folder, ext), exist_ok=True)
    os.rename(path, os.path.join(folder, ext, name))
EOF
python3 organize.py downloads
ls downloads
```

`os.listdir` מחזירה שמות בלבד, ולכן `os.path.join` בונה את הנתיב המלא, ו-`os.path.isfile` מדלגת על תיקיות שכבר היו שם. הסיומת היא הטקסט אחרי הנקודה האחרונה, ולכן `rsplit(".", 1)` מפצלת פעם אחת בלבד, מהסוף: `backup.tar.gz` נותן `gz`. המלכודת היא קובץ בלי סיומת, כמו `todo`: אין בשם נקודה, ולכן `name.split(".")[1]` זורקת `IndexError`, וסקריפט שמטפל רק בשמות עם נקודה קורס או משאיר את הקובץ הזה במקום. בודקים קודם אם יש נקודה ומשתמשים בתיקייה `other` כברירת מחדל. גם `os.path.splitext(name)[1]` עובד, אבל הוא משאיר את הנקודה ונותן טקסט ריק לשם בלי נקודה, ולכן מסירים את הנקודה וחוזרים ל-`other`.
