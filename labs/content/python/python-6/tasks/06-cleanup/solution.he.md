# פתרון

```bash
cat > ~/cleanup.py <<'EOF'
import os
import sys
import time

args = sys.argv[1:]
dry_run = "--dry-run" in args
days = int(args[args.index("--days") + 1])
folder = args[-1]
limit = time.time() - days * 86400
for base, subfolders, names in os.walk(folder):
    for name in names:
        path = os.path.join(base, name)
        if os.path.getmtime(path) < limit:
            if dry_run:
                print("would delete", path)
            else:
                os.remove(path)
EOF
python3 cleanup.py --days 7 --dry-run scratch
python3 cleanup.py --days 7 scratch
ls -R scratch
```

המספר בא מיד אחרי `--days`, ולכן `args.index("--days") + 1` מוצא אותו בכל מקום שבו הדגל עומד, והתיקייה היא תמיד הארגומנט האחרון. קובץ הוא ישן כשזמן השינוי שלו קטן מ-`limit`, הרגע ש-7 ימים (7 כפול 86400 שניות) לפני עכשיו, ולכן קובץ צעיר מעט נשאר וקובץ ישן מעט נמחק. `os.walk` מחזירה ב-`names` רק קבצים, ולכן תיקיות אף פעם לא נמחקות, ושם בלי סיומת מטופל כמו כל שם. עם `--dry-run` הסקריפט רק מדפיס, ו-`os.remove` אף פעם לא מגיעה לריצה: תמיד מריצים קודם הרצה יבשה.
