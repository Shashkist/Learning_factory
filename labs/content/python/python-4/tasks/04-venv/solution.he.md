# פתרון

```bash
cd ~/proj
python3 -m venv .venv
.venv/bin/python report.py
cat report.txt
```

`python3 -m venv .venv` יוצר תיקייה עם עותק משלה (בעצם קישור) של מפרש Python, קובץ `pyvenv.cfg` שרושם איפה גר ה-Python הבסיסי, את `bin/activate` בשביל ה-shell, ותיקיית `site-packages` ריקה שאליה `pip install` מתקין חבילות לפרויקט הזה בלבד. חבילות שמותקנות בתוכה לא נוגעות ב-Python של המערכת.

משתמשים בסביבה על ידי הרצת המפרש שלה: `.venv/bin/python`. ה-Python הזה רואה שהוא יושב ליד `pyvenv.cfg`, ולכן ה-`sys.prefix` שלו הוא הסביבה, ו-`report.py` רושם את זה ב-`report.txt`. הרצה של אותו סקריפט עם `python3` של המערכת נותנת דוח עם ה-prefix של המערכת, והבדיקה לא מקבלת אותו.

במקום להקליד את הנתיב כל פעם אפשר להריץ `source .venv/bin/activate`: הוא שם את `.venv/bin` בראש ה-`PATH`, ולכן `python` רגיל הוא ה-Python של הסביבה עד שמריצים `deactivate`.
