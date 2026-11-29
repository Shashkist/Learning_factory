# פתרון

```bash
cat > ~/dedupe.py <<'EOF'
import sys

seen = set()
result = []
for word in sys.argv[1:]:
    if word not in seen:
        seen.add(word)
        result.append(word)

print(" ".join(result))
EOF
python3 ~/dedupe.py pear apple pear fig apple
```

ל-`set` אין סדר, ולכן הוא רק זוכר אילו מילים כבר ראינו, והרשימה `result` שומרת על הסדר. הבדיקה `word not in seen` מהירה גם ברשימות ארוכות. דרך קצרה יותר היא `" ".join(dict.fromkeys(sys.argv[1:]))`: dict שומר על הסדר שבו המפתחות נוספו, ומפתח שחוזר נשמר פעם אחת.
