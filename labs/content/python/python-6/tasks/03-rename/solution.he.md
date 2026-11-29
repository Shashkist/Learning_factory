# פתרון

```bash
cat > ~/rename.py <<'EOF'
import os
import sys
import time

folder = sys.argv[1]
for name in os.listdir(folder):
    path = os.path.join(folder, name)
    if os.path.isfile(path) and name.endswith(".txt"):
        day = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(path)))
        os.rename(path, os.path.join(folder, day + "_" + name))
EOF
python3 rename.py documents
ls documents
```

`os.listdir` מציגה רק את השמות שנמצאים ישירות בתיקייה, ולכן אף פעם לא נכנסים לתתי-תיקיות. `os.path.isfile` מוציאה תיקייה ששמה במקרה דומה ל-`archive.txt`, ו-`endswith(".txt")` מוציאה את `notes.txt.bak` ואת `data.csv`. התאריך בא מזמן השינוי של הקובץ ולא מהיום: `os.path.getmtime` נותנת שניות, `time.localtime` הופכת אותן לתאריך, ו-`time.strftime` כותבת אותו כ-`2024-03-05`. הנתיב החדש נבנה באותה תיקייה עם `os.path.join`, ולכן `os.rename` משנה את השם במקום והתוכן נשאר.
