# branch, commit ו-merge

‏`~/project` הוא repository על ה-branch ‏`main` עם שני commits ותיקיית עבודה נקייה. הוסיפו פיצ'ר login ב-branch משלו והחזירו אותו ל-`main`.

1. צרו branch בשם `feature` ועברו אליו.
2. על `feature` צרו קובץ `login.py` (בכל תוכן) ועשו לו commit עם ההודעה `Add login`.
3. חזרו ל-`main` ועשו merge של `feature` לתוכו. בסוף `main` חייב להכיל את `login.py` ואת ה-commit `Add login`.

רמז: `git switch -c NAME` יוצר branch ועובר אליו, ו-`git switch main` חוזר. `git merge NAME` מביא את ה-commits של ה-branch הזה אל ה-branch שאתם נמצאים בו. `git branch` ו-`git log --oneline` מראים איפה אתם.
