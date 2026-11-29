# פתרון

```bash
cd ~/project
git diff
git diff -U0 -- settings.conf | grep '^+[^+]' | cut -c2- > ~/changed-line.txt
cat ~/changed-line.txt
```

`git diff` משווה את תיקיית העבודה ל-commit האחרון. השורה שמתחילה ב-`-` היא איך השורה נראתה ב-commit, והשורה שמתחילה ב-`+` היא איך היא נראית עכשיו. התשובה היא שורת ה-`+` בלי הסימן. אפשר להעתיק אותה ידנית לקובץ, או לתת ל-`grep '^+[^+]'` לבחור את השורה שמתחילה בפלוס אחד (‏`[^+]` מדלג על שורת הכותרת `+++`) ול-`cut -c2-` להוריד את התו הראשון. השינוי חייב להישאר בלי commit: ‏`git commit -a` או `git checkout -- settings.conf` היו מוציאים אותו מה-diff.
