# פתרון

```bash
cat > ~/common.py <<'EOF'
import sys


def names(path):
    return {line.strip() for line in open(path) if line.strip()}


for name in sorted(names(sys.argv[1]) & names(sys.argv[2])):
    print(name)
EOF
python3 ~/common.py ~/a.txt ~/b.txt
```

הפונקציה `names()` בונה set מקובץ: כל שורה עוברת strip, ושורה ריקה מדלגים עליה. ב-set כל ערך נשמר פעם אחת, ולכן שם שחוזר נשמר פעם אחת. האופרטור `&` הוא החיתוך של שתי קבוצות, הערכים שנמצאים בשתיהן. ל-set אין סדר, ולכן `sorted(...)` מסדר את השמות לפי האלפבית לפני שמדפיסים אותם.
