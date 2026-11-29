# ה-repository הראשון שלכם

בתיקייה `~/project` יש קובץ אחד, `README.md`, ועדיין אין repository של Git. שימו אותה תחת בקרת גרסאות.

1. הפכו את `~/project` ל-repository של Git.
2. הגדירו את הזהות שלכם בהגדרות של ה-repository עצמו: `user.name` הוא `Lab Student` ו-`user.email` הוא `student@example.com`. הגדרה גלובלית לא נחשבת כאן; הגדירו אותן עבור ה-repository הזה בלבד.
3. עשו commit ל-`README.md` עם ההודעה `Add README`.

רמז: `git init` יוצר repository. `git config KEY VALUE` קובע ערך ב-repository הנוכחי. קובץ צריך להיות ב-staging עם `git add` לפני ש-`git commit -m "message"` יכול לשמור אותו. `git log` מראה את ה-commits.
