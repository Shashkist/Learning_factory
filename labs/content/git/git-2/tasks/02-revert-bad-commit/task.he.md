# ביטול commit רע תוך שמירה על ההיסטוריה

`~/project` הוא repository על `main` עם ארבעה commits. השלישי, `Enable debug mode`, הדליק בטעות את ה-debug בקובץ `app.py`. ה-commit ‏`Add tests` בא אחריו.

בטלו את ה-commit הרע **באמצעות commit חדש**, כך שההיסטוריה נשמרת: ה-commits הישנים נשארים ואף אחד לא צריך לשכתב דבר.

רמז: `git log --oneline` מראה את ה-commits ואת ה-hashes הקצרים שלהם. ‏`git revert HASH` יוצר commit שעושה את ההפך מה-commit ‏`HASH`.
