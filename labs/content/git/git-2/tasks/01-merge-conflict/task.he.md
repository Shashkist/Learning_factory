# merge של branch ופתרון conflict

`~/project` הוא repository על ה-branch ‏`main`. גם ב-`feature` וגם ב-`main` שונתה השורה `status:` בקובץ `notes.txt`, ולכן ה-merge ביניהם ייצור conflict.

1. על `main` הריצו `git merge feature`. Git נעצר: ‏`notes.txt` ב-conflict.
2. ערכו את `notes.txt`: מחקו את סימני ה-conflict ושמרו **את שתי** שורות ה-`status:`, וגם את השורות `title:` ו-`footer:`, כל אחת פעם אחת.
3. עשו `git add` לקובץ וסגרו את ה-merge ב-commit (בכל הודעה).

בסוף `main` חייב להיות merge commit של שני ה-branches.

רמז: `git status` מראה את הקובץ שב-conflict. הסימנים הם השורות `<<<<<<<`, ‏`=======` ו-`>>>>>>>`. אחרי שתיקנתם את הקובץ: `git add notes.txt` ואז `git commit`.
