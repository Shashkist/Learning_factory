# פתרון

```bash
cat > ~/fizz.py <<'EOF'
for i in range(1, 31):
    if i % 15 == 0:
        print("FizzBuzz")
    elif i % 3 == 0:
        print("Fizz")
    elif i % 5 == 0:
        print("Buzz")
    else:
        print(i)
EOF
python3 ~/fizz.py > ~/fizz.txt
cat ~/fizz.txt
```

הסדר חשוב: כפולה של שניהם, כמו 15 או 30, היא גם כפולה של 3, ולכן אם הבדיקה `i % 3` הייתה באה קודם היא הייתה מדפיסה `Fizz` ולא מגיעה אף פעם ל-`FizzBuzz`. בודקים קודם את המקרה הספציפי ביותר. `range(1, 31)` נותן 1 עד 30, כי ערך העצירה לא נכלל.
