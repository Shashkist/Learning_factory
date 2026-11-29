# מודול וסקריפט ראשי

מפצלים תוכנית קטנה לשני קבצים.

1. בקובץ `~/helpers.py` הגדירו פונקציה `greet(name)` ש**מחזירה** את הטקסט `Hello, NAME!`, עם השם במקום `NAME`. עבור `Dana` היא מחזירה `Hello, Dana!`. היא מחזירה את הטקסט ולא מדפיסה אותו.
2. בקובץ `~/main.py` ייבאו את `greet` מ-`helpers`, והדפיסו בדיוק את מה ש-`greet` מחזירה עבור השם שנתנו בשורת הפקודה: `python3 main.py Dana` מדפיס `Hello, Dana!`.

`main.py` מדפיס את השורה הזאת ושום דבר אחר ב-stdout, ולא כלום ב-stderr.

נסו מתיקיית הבית: `python3 main.py Dana`

רמז: `from helpers import greet` עובד כי Python מחפש את `helpers.py` בתיקייה של הסקריפט שמריצים. הבדיקה גם שמה `helpers.py` אחר ליד עותק של `main.py` שלכם, ולכן `main.py` חייב להשתמש ב-`greet` שהוא מייבא.
