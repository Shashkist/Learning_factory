# פתרון

```bash
cat > ~/helpers.py <<'EOF'
def greet(name):
    return "Hello, " + name + "!"
EOF
cat > ~/main.py <<'EOF'
import sys
from helpers import greet

print(greet(sys.argv[1]))
EOF
python3 main.py Dana
```

קובץ עם קוד Python הוא מודול. `from helpers import greet` גורם ל-Python למצוא את `helpers.py` ליד הסקריפט, להריץ אותו פעם אחת, ולתת ל-`main.py` את הפונקציה `greet`. הפונקציה **מחזירה** את הטקסט, ולכן מי שקורא לה מחליט מה לעשות איתו: כאן `main.py` מדפיס אותו. אילו `greet` הייתה מדפיסה בעצמה, לא היה ל-`main.py` מה להדפיס, ו-`print(greet(...))` היה מציג `None`.

הפונקציה בקובץ משלה היא מה שהופך אותה לשימושית שוב: כל סקריפט אחר יכול לייבא את `greet` בלי להעתיק אותה.
