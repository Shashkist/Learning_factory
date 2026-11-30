# פתרון

כתבו את הסקריפט `~/warn_count.py`:

```python
count = 0
with open("log.txt") as f:
    for line in f:
        if "WARN" in line:
            count += 1
print(count)
```

הריצו אותו מתיקיית הבית:

```bash
python3 warn_count.py > ~/warn-count.txt
cat ~/warn-count.txt
```

הסקריפט קורא את הקלט בשם הפשוט שלו, ולכן הבדיקה יכולה להריץ אותו על קובץ אחר בתיקייה אחרת.

`for line in f:` קורא את הקובץ שורה אחת בכל פעם, ו-`"WARN" in line` הוא `True` לשורה שמכילה את הטקסט, ולכן `count` עולה באחד על כל שורה כזאת. שורה עם `WARN` פעמיים היא עדיין שורה אחת, ו-`WARNING` מכיל את `WARN`, ולכן הוא נספר גם. הבדיקה רגישה לאותיות גדולות וקטנות: `warn` באותיות קטנות הוא טקסט אחר ולא נספר.

דרך קצרה יותר היא `sum("WARN" in line for line in f)`, כי `True` נספר כ-1. אל תשתמשו ב-`f.read().count("WARN")`: זה סופר כל מופע, ולכן שורה עם `WARN` פעמיים תיספר פעמיים.
