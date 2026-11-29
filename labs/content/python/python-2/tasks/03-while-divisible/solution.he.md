# פתרון

```bash
cat > ~/divisible.py <<'EOF'
import sys

a = int(sys.argv[1])
b = int(sys.argv[2])
n = 1
while n % a != 0 or n % b != 0:
    n += 1
print(n)
EOF
python3 ~/divisible.py 7 5
python3 ~/divisible.py 4 6
```

הלולאה ממשיכה כל עוד המועמד נכשל לפחות באחת משתי הבדיקות, ולכן התנאי מחבר את הכישלונות עם `or`: עוצרים רק כש-`n` מתחלק ב-`a` וגם ב-`b`. מתחילים מ-`1` (ולא מ-`0`, שכל מספר מחלק) כדי שההתאמה הראשונה תהיה החיובית הקטנה ביותר. הארגומנטים הם strings, ולכן `int()` בא קודם.
