# פתרון

```bash
cat > ~/disk_report.py <<'EOF'
import os
import sys

root = sys.argv[1]
files = []
for folder, subfolders, names in os.walk(root):
    for name in names:
        path = os.path.join(folder, name)
        files.append((os.path.getsize(path), os.path.relpath(path, root)))
files.sort(reverse=True)
for size, path in files[:5]:
    print(size, path)
EOF
python3 disk_report.py data
```

`os.walk` עוברת על כל הרמות, וב-`names` יש רק קבצים, ולכן תיקיות אף פעם לא נרשמות. כל קובץ הופך לזוג `(size, path)` כשהגודל בא ראשון, ולכן `sort(reverse=True)` מסדרת את הזוגות מהגודל הגדול ביותר כלפי מטה. `[:5]` משאירה חמישה זוגות, ו-`print(size, path)` מפרידה בין שני הערכים ברווח. `os.path.relpath` חותכת את שם התיקייה מההתחלה, ולכן הנתיב הוא ביחס לתיקייה שקיבלתם.
