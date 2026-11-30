# פתרון

```bash
cd ~/project
git init
git config user.name "Lab Student"
git config user.email "student@example.com"
git add README.md
git commit -m "Add README"
git log
```

`git init` יוצר את התיקייה הנסתרת `.git` שמחזיקה את כל ההיסטוריה. `git config` בלי `--global` כותב ל-`.git/config`, ההגדרות של ה-repository הזה בלבד, וכל commit לוקח ממנו את ה-author. commit שומר את מה שנמצא ב-staging, ולכן `git add README.md` בא קודם; `git commit` לבד יגיד שאין מה לעשות לו commit. `git log` מראה את ה-commit החדש עם ההודעה וה-author שלו.
