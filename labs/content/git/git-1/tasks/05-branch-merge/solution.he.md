# פתרון

```bash
cd ~/project
git switch -c feature
echo 'def login(): pass' > login.py
git add login.py
git commit -m "Add login"
git switch main
git merge feature
git log --oneline
```

branch הוא תווית שאפשר להזיז, שמצביעה על commit. הפקודה `git switch -c feature` יוצרת אותו ומעבירה אליו את `HEAD`, ולכן ה-commit החדש שייך ל-`feature` ו-`main` נשאר במקומו. אחרי שחוזרים ל-`main`, `git merge feature` מביא את ה-commit פנימה. מכיוון ש-`main` לא זז מאז שנוצר `feature`, Git רק מזיז את התווית של `main` קדימה (fast-forward); אילו היו ל-`main` commits חדשים משלו, Git היה יוצר במקום זה merge commit. שתי התוצאות תקינות. `git log --oneline` על `main` מראה עכשיו את `Add login` מעל שני ה-commits הישנים.
