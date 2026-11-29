# פתרון

```bash
cat > ~/read_config.py <<'EOF'
import sys

try:
    with open(sys.argv[1]) as f:
        print(f.readline().rstrip("\n"))
except FileNotFoundError:
    print("missing config")
EOF
python3 read_config.py app.conf
python3 read_config.py missing.conf
```

`f.readline()` מחזירה את השורה הראשונה כולל תו השורה החדשה שלה, ו-`rstrip("\n")` מסיר אותו, כי `print` מוסיף אחד משלו. `open` זורקת `FileNotFoundError` כשהקובץ לא קיים. הבלוק `except FileNotFoundError` רץ רק עבור השגיאה הזאת, מדפיס את המשפט, והסקריפט מסתיים כרגיל בקוד יציאה 0.

העיקר הוא לתפוס את השגיאה האחת שמצפים לה. בעיה אחרת, למשל שגיאת כתיב בקוד, צריכה עדיין לעצור את הסקריפט בקול רם ולא להדפיס `missing config`.
