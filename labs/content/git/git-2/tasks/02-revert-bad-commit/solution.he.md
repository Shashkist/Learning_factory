# פתרון

```bash
cd ~/project
git log --oneline          # find the short hash of "Enable debug mode"
git revert HASH            # save the proposed message
git log --oneline
```

‏`git revert` לא מוחק שום דבר. הוא מוסיף commit חדש שהשינוי שלו הפוך לשינוי של ה-commit הרע, ולכן `app.py` חוזר לתוכן הישן ו-`tests.py` נשאר. ההיסטוריה רק גדלה, ולכן `revert` היא הדרך הבטוחה לבטל commit שאולי כבר יש לאנשים אחרים. גם commit שעשיתם ביד ושמחזיר בדיוק את `app.py` הישן יתקבל, אבל `git revert` עושה את זה בלי טעויות הקלדה.
