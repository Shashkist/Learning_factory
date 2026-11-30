# לעשות מחדש את ה-commit האחרון עם הודעה טובה יותר

`~/project` הוא repository על `main`. ל-commit האחרון יש הודעה גרועה, `wip stuff`, והוא מוסיף את `login.py`.

בטלו את ה-commit הזה **אבל שמרו את השינויים שלו** (כך ש-`login.py` נשאר ב-staging), ואז עשו commit מחדש עם ההודעה `Add login page`. בסוף ההיסטוריה היא `Add README`, ‏`Add app.py`, ‏`Add login page`, וה-commit ‏`wip stuff` נעלם.

רמז: `git reset` מזיז את ה-branch אחורה. האפשרות `--soft` משאירה את השינויים ב-staging. ‏`HEAD~1` פירושו commit אחד לפני האחרון. אחר כך `git commit -m "..."`.
