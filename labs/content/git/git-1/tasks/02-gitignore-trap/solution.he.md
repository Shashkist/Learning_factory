# פתרון

```bash
cd ~/project
echo '*.log' > .gitignore
git rm --cached app.log
git add .gitignore
git commit -m "Ignore log files"
git show --stat
```

המלכודת: `.gitignore` משפיע רק על קבצים ש-Git עדיין לא עוקב אחריהם. הקובץ `app.log` כבר הוכנס ל-staging עם `git add`, כלומר הוא ב-index, ו-Git ממשיך לעקוב אחריו בלי קשר למה שכתוב ב-`.gitignore`. אם תעשו commit רק ל-`.gitignore`, גם `app.log` ייכנס ל-commit. הפקודה `git rm --cached app.log` מסירה את הקובץ מה-index בלבד ומשאירה אותו בדיסק; מכאן הכלל `*.log` שומר אותו בחוץ, ו-`git status` כבר לא מציג אותו. אם כבר עשיתם commit בטעות, הריצו `git rm --cached app.log` ואז `git commit --amend -m "Ignore log files"`. הפקודה `git rm app.log` בלי `--cached` הייתה מוחקת את הקובץ גם מהדיסק, וזה לא מה שרוצים כאן.
