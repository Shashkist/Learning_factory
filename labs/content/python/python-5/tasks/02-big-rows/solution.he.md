# פתרון

כתבו את הסקריפט `~/big.py`:

```python
import csv

with open("sales.csv", newline="") as src, open("big.csv", "w", newline="") as out:
    reader = csv.DictReader(src)
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames)
    writer.writeheader()
    for row in reader:
        if float(row["amount"]) > 100:
            writer.writerow(row)
```

הריצו אותו מתיקיית הבית:

```bash
python3 big.py
cat ~/big.csv
```

הסקריפט קורא את הקלט בשם הפשוט שלו, ולכן הבדיקה יכולה להריץ אותו על קובץ אחר בתיקייה אחרת.

`csv.DictReader` קורא את הכותרת ונותן כל שורה כ-dict. `csv.DictWriter` עם `fieldnames=reader.fieldnames` כותב את אותן עמודות, `writeheader()` כותב את שורת הכותרת, ו-`writerow(row)` כותב שורה. ה-writer מוסיף מרכאות לבד איפה שתא צריך אותן, כמו שם המוצר שיש בו פסיק, ולכן הקובץ נשאר קובץ CSV תקין.

הבדיקה היא `> 100` ולא `>= 100`: שורה עם `100` בדיוק נשארת בחוץ. ההשוואה צריכה מספר, ולכן `float(row["amount"])`, כי הטקסט `"99.99"` והטקסט `"100.00"` מושווים אות אחרי אות ולא לפי ערך. `newline=""` נכתב בשתי הקריאות ל-`open`, כמו שמודול `csv` מבקש.
