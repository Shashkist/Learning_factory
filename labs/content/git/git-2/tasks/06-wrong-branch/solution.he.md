# פתרון

```bash
cd ~/project
git log --oneline          # Add search is on main
git switch feature
git merge main             # fast-forward: feature gets Add search
git switch main
git reset --hard HEAD~1    # main goes back to Add app.py
git log --oneline main
git log --oneline feature
```

הסדר חשוב. קודם שומרים את ה-commit ב-`feature` (‏`git merge main` שהוא fast-forward, או `git cherry-pick main`, או `git branch -f feature main`), ורק אחר כך מחזירים את `main` אחורה עם `git reset --hard HEAD~1`. אם מריצים את ה-reset קודם, ה-commit לא נמצא באף branch ונעלם מ-`git log`. הוא לא אבד סופית: ‏`git reflog` עדיין מציג אותו, ו-`git branch -f feature HASH` (או `cherry-pick` של ה-hash הזה) שומר אותו. אבל לשמור קודם זו הדרך הבטוחה, ואז אין צורך ברשת ביטחון בכלל.
