# להניח עבודה בצד, לתקן שגיאת כתיב ב-branch אחר ולחזור

`~/project` הוא repository על `main`. ב-`todo.txt` יש לכם שורה שלישית שלא נעשה לה commit. ל-branch ‏`hotfix` יש שינוי משלו ב-`todo.txt`, ולכן `git switch hotfix` נדחה כל עוד העבודה שלכם בדרך.

1. הניחו בצד את העבודה שלא נעשה לה commit.
2. עברו ל-`hotfix`. ב-`README.md` תקנו את שגיאת הכתיב `Helo` ל-`Hello`, ועשו commit עם ההודעה `Fix typo`.
3. חזרו ל-`main` והחזירו את העבודה שלכם.

בסוף `main` לא השתנה, ב-`todo.txt` שוב יש את השורה השלישית שלכם, ולא נשאר דבר ב-stash.

רמז: ‏`git stash` מניח את השינויים בצד ו-`git stash pop` מחזיר אותם ומוחק את הרשומה. ‏`git stash list` מראה מה מחכה.
