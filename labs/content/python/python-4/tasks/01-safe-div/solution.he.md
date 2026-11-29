# פתרון

```bash
cat > ~/safe_div.py <<'EOF'
import sys

a = int(sys.argv[1])
b = int(sys.argv[2])
try:
    print(a / b)
except ZeroDivisionError:
    print("cannot divide by zero")
EOF
python3 safe_div.py 10 2
python3 safe_div.py 5 0
```

`/` הוא חילוק אמיתי, ולכן `10 / 2` נותן `5.0`, מספר מסוג float. כש-`b` הוא 0, החילוק זורק `ZeroDivisionError`. בלי ה-`try` הסקריפט היה נעצר עם traceback וקוד יציאה 1. עם `except ZeroDivisionError` מטפלים רק בשגיאה הזאת: הסקריפט מדפיס משפט משלו ומסתיים כרגיל בקוד יציאה 0.

גם `if b == 0:` לפני החילוק עובד. את הדרך של `try` ו-`except` כדאי ללמוד כאן, כי כך מטפלים בשגיאות שלא קל לבדוק מראש.
