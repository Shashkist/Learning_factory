# פתרון

```bash
cat > ~/utils.py <<'EOF'
def is_even(n):
    return n % 2 == 0


def factorial(n):
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result


def count_vowels(s):
    count = 0
    for ch in s.lower():
        if ch in "aeiou":
            count += 1
    return count
EOF
cd ~ && python3 -c "import utils; print(utils.is_even(4), utils.factorial(5), utils.count_vowels('hello'))"
```

`n % 2 == 0` כבר הוא `True` או `False`, ולכן אפשר להחזיר אותו כמו שהוא. ב-`factorial` המכפלה מתחילה ב-`1`, ולכן `factorial(0)` ו-`factorial(1)` נותנות `1` בלי מקרה מיוחד: `range(2, 1)` ריק והלולאה לא רצה אף פעם. `s.lower()` הופך קודם את הטקסט לאותיות קטנות, ולכן רשימה אחת של תנועות מכסה את שני המקרים. פונקציה שרק עושה `print` מחזירה `None`, ומי שקורא לה לא מקבל כלום לעבוד איתו.
