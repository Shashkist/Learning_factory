# פתרון

```bash
cat > ~/sum.py <<'EOF'
total = 0
for i in range(1, 101):
    total += i
print(total)
EOF
python3 ~/sum.py > ~/sum.txt
cat ~/sum.txt
```

`range(1, 101)` נותן 1, 2, ..., 100: ערך העצירה (101) אף פעם לא נכלל, ולכן כדי להגיע ל-100 עוצרים ב-101. `range(1, 100)` היה נעצר ב-99 ונותן סכום שחסרים בו בדיוק 100. הלולאה מוסיפה כל ערך ל-`total`, ו-`>` שולח את מה ש-`print` כותב אל הקובץ.
