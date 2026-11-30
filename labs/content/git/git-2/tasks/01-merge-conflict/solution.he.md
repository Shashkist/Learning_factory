# פתרון

```bash
cd ~/project
git merge feature          # CONFLICT in notes.txt
nano notes.txt             # keep both status lines, delete the <<<<<<<, ======= and >>>>>>> lines
git add notes.txt
git commit                 # accept the proposed message
git log --oneline --graph
```

אחרי התיקון הקובץ מכיל ארבע שורות: ‏`title: Team notes`, שורת ה-`status:` מ-`main`, שורת ה-`status:` מ-`feature`, ו-`footer: end`. conflict פירושו ששני ה-branches שינו את אותן שורות, ולכן Git לא יכול לבחור. Git כותב את שתי הגרסאות בין סימנים וממתין לכם. העריכה של הקובץ היא הפתרון; ‏`git add` אומר ל-Git שה-conflict נפתר; ‏`git commit` יוצר את ה-merge commit עם שני הורים. אם הסתבכתם, `git merge --abort` מחזיר למצב שלפני ה-merge.
