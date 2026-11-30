# commit שנעשה על ה-branch הלא נכון

`~/project` הוא repository על `main` עם שלושה commits: ‏`Add README`, ‏`Add app.py` ו-`Add search`. ה-commit ‏`Add search` (הוא מוסיף את `search.py`) נעשה על `main` בטעות. הוא שייך ל-branch ‏`feature`, שמצביע על `Add app.py`.

העבירו את ה-commit: ‏`feature` חייב לקבל את `Add search`, ו-`main` חייב להסתיים שוב ב-`Add app.py`. אל תאבדו את ה-commit בדרך, והשאירו תיקיית עבודה נקייה.

רמז: ‏`git log --oneline` על שני ה-branches מראה איפה ה-commit. חשבו על איזה branch מתקנים קודם.
