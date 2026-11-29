# שומרים את ה-log מחוץ ל-repository

ב-`~/project` יש repository עם commit אחד, `Add README`. קובץ log, `app.log`, הוסף אליו הרגע עם `git add` וממתין ל-commit. אף אחד לא רוצה קבצי log בהיסטוריה.

1. צרו `.gitignore` ב-`~/project` שגורם ל-Git להתעלם מכל קובץ שמסתיים ב-`.log`, כלומר `*.log`.
2. עשו commit לתוצאה עם ההודעה `Ignore log files`. בסוף ה-commit צריך להכיל את `.gitignore` ולא להכיל את `app.log`.
3. הקובץ `app.log` חייב להישאר בדיסק, עם התוכן שלו, ב-`~/project`.

רמז: `git status` מראה מה ב-staging ומה לא במעקב. `git show --stat` מציג את הקבצים של ה-commit האחרון, ו-`git log` מראה את ה-commits.
