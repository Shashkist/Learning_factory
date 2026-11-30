# פתרון

```bash
cd ~/project
git reset --soft HEAD~1
git status                 # login.py is staged
git commit -m "Add login page"
git log --oneline
```

‏`git reset --soft HEAD~1` מזיז את `main` commit אחד אחורה ולא נוגע ב-index ובתיקיית העבודה, ולכן התוכן של `wip stuff` ממתין, ב-staging, ל-commit חדש. ה-commit החדש יושב ישר על `Add app.py`; הישן כבר לא בהיסטוריה. ‏`git commit --amend -m "Add login page"` נותן את אותה תוצאה בצעד אחד. השתמשו בזה רק על commits שלא שיתפתם עם אף אחד, כי זה משכתב היסטוריה.
