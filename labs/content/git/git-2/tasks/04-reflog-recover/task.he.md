# שחזור commit שאבד ב-`git reset --hard`

`~/project` הוא repository על `main`. היה בו commit בשם `Add payment module` שהוסיף את `pay.py`, אבל הוא אבד בגלל `git reset --hard`: ‏`main` מסתיים עכשיו ב-`Add app.py` ואף branch לא מצביע על ה-commit של התשלום.

החזירו את ה-commit: ‏`main` חייב להסתיים שוב ב-`Add payment module`, ו-`pay.py` חייב להיות בתיקיית העבודה.

רמז: Git זוכר איפה היה `HEAD`. ‏`git reflog` מציג את זה, מהחדש לישן, עם hashes קצרים. אחר כך מזיזים את `main` חזרה ל-hash הזה.
