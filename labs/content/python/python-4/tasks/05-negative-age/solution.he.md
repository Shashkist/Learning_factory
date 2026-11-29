# פתרון

```bash
cat > ~/age.py <<'EOF'
def check_age(age):
    if age < 0:
        raise ValueError("age cannot be negative")
    return age
EOF
python3 -c 'import age; print(age.check_age(30))'
python3 -c 'import age; age.check_age(-1)'
```

`raise` גורם לפונקציה לעצור מיד ולשלוח שגיאה למי שקרא לה. `ValueError` היא השגיאה הרגילה למצב של "הסוג נכון אבל הערך לא", והטקסט שבתוך הסוגריים הוא ההודעה שהקורא רואה. כשהגיל תקין הפונקציה מגיעה ל-`return age` ומחזירה אותו כמו שהוא, ולכן `0` עובר כי `0 < 0` לא מתקיים.

עדיף לזרוק שגיאה מאשר להחזיר ערך מיוחד כמו `-1`: קורא ששכח לבדוק ערך מיוחד ממשיך לעבוד עם נתון פגום, ואילו שגיאה אי אפשר להתעלם ממנה בטעות. הקורא יכול לטפל בה עם `try` ו-`except ValueError`.
