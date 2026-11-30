# פתרון

```bash
cd ~/project
git stash
git switch hotfix
sed -i 's/Helo/Hello/' README.md
git commit -am "Fix typo"
git switch main
git stash pop
git stash list             # empty
```

‏`git stash` שומר את השינויים שלא נעשה להם commit ומשאיר תיקיית עבודה נקייה, ולכן המעבר מותר. התיקון נעשה ב-commit על `hotfix`, שם הוא שייך, ו-`main` נשאר כפי שהיה. ‏`git stash pop` מחיל את השינויים השמורים על `main` ומוחק את רשומת ה-stash; ‏`git stash apply` היה משאיר את הרשומה, ואז צריך עוד `git stash drop`.
