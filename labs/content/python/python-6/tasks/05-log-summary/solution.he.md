# פתרון

```bash
cat > ~/log_summary.py <<'EOF'
import sys

days = {}
for line in open(sys.argv[1]):
    parts = line.split()
    if len(parts) < 3 or parts[2] not in ("ERROR", "WARN", "INFO"):
        continue
    counts = days.setdefault(parts[0], {"ERROR": 0, "WARN": 0, "INFO": 0})
    counts[parts[2]] += 1
for day in sorted(days):
    c = days[day]
    print(day, "ERROR=" + str(c["ERROR"]), "WARN=" + str(c["WARN"]), "INFO=" + str(c["INFO"]))
EOF
python3 log_summary.py app.log
```

`split()` יוצרת רשימת מילים, ולכן לשורה ריקה או קצרה יש פחות משלושה חלקים ומדלגים עליה. בדיקה של `parts[2]` מול הטאפל המדויק סופרת רק `ERROR`, `WARN` ו-`INFO`: `WARNING` היא מילה אחרת, ל-`error` יש אותיות אחרות, והודעה שמכילה את המילה `ERROR` נמצאת במקום מאוחר יותר. `setdefault` יוצרת את שלושת המונים באפס בפעם הראשונה שיום מופיע, ולכן אפס תמיד מודפס. התאריכים כתובים בצורה `YYYY-MM-DD`, ולכן מיון שלהם כטקסט שם את היום הישן ביותר ראשון.
