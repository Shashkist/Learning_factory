# פתרון

```bash
cd ~/project
git log --oneline
git log --diff-filter=A --oneline -- config.yml
git log --diff-filter=A --format=%h -- config.yml > ~/config-commit.txt
```

`git log -- config.yml` מציג את ה-commits שנגעו בנתיב הזה, ו-`--diff-filter=A` משאיר רק את אלה שבהם הקובץ **נוסף** (Added), ולכן מודפס commit אחד בדיוק. חיפוש המילה "config" בלוג הוא מלכודת: הוא מוצא את ה-commit שרק מזכיר את הקובץ בהודעה ומפספס את האמיתי. `--format=%h` מדפיס רק את ה-hash הקצר, וזה מה שהקובץ צריך. בדקו את התוצאה עם `git show --stat HASH`: ‏`config.yml` מופיע שם כקובץ היחיד של ה-commit.
