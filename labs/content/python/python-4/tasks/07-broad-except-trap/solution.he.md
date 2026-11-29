# פתרון

```bash
cat > ~/stats.py <<'EOF'
import sys


def average(values):
    try:
        return sum(values) / len(values)
    except ZeroDivisionError:
        return "no numbers"


if __name__ == "__main__":
    print(average([float(a) for a in sys.argv[1:]]))
EOF
python3 stats.py 2 4 6
python3 stats.py
```

המלכודת: בקובץ ההתחלתי נכתב השם `totl` במקום `total`, שגיאת כתיב (typo). Python זורקת `NameError` על שם שלא קיים, אבל הקובץ ההתחלתי עטף את הקוד ב-`except Exception:`, שתופס כמעט כל שגיאה, ולכן ה-`NameError` נתפס והפונקציה החזירה `no numbers` גם עבור קלט תקין. לא היה traceback וקוד היציאה היה 0, אז הבאג היה בלתי נראה: הפלט נראה כמו תשובה לגיטימית.

תיקון שגיאת הכתיב הוא רק חצי מהעבודה. כשה-`except Exception:` עדיין שם, שגיאת הכתיב הבאה, או `average(["a", "b"])` שזורקת `TypeError`, שוב יהפכו ל-`no numbers` שקט. השגיאה שבאמת מצפים לה היא `ZeroDivisionError`, מהחילוק ב-`len(values)` כשהרשימה ריקה. תופסים רק אותה: כל שגיאה אחרת עוצרת את התוכנית עם traceback שמסביר מה לא בסדר.

בדיקה של רשימה ריקה עם `if not values:` לפני החילוק עובדת גם היא, ואז בכלל לא צריך `except`.
