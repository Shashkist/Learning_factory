# פתרון

```bash
cd ~/project
git reflog                 # find the line "commit: Add payment module" and its hash
git reset --hard HASH
git log --oneline
ls pay.py
```

ה-`reflog` הוא היומן המקומי של כל המקומות שבהם `HEAD` היה. commit שאף branch לא מצביע עליו לא נמחק מיד: הוא נשאר זמן מה ב-object store (שבועות, כברירת מחדל), וה-`reflog` עדיין מציין אותו. ‏`git reset --hard HASH` מזיז את `main` אליו ומשחזר את תיקיית העבודה. גם `git merge HASH` יעבוד, כי ה-commit הוא צאצא של המקום שבו `main` נמצא עכשיו. זכרו את זה כשמאבדים עבודה: אל תיבהלו ואל תריצו `git gc`, קודם הסתכלו ב-`reflog`.
