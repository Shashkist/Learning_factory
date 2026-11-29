# סביבה וירטואלית

בתיקייה `~/proj` יש פרויקט קטן עם סקריפט, `~/proj/report.py`. כשהוא רץ הוא כותב את `~/proj/report.txt` עם עובדות על ה-Python שהריץ אותו.

1. בתוך `~/proj` צרו סביבה וירטואלית בתיקייה בשם `.venv`: `python3 -m venv .venv`. היא תהיה ב-`~/proj/.venv`.
2. הריצו את `report.py` עם ה-Python של הסביבה הזאת, ולא עם `python3` של המערכת: `.venv/bin/python report.py` מתוך `~/proj`.

אל תערכו את `report.py`, הוא חלק מהמעבדה. בסוף, `~/proj/report.txt` קיים ונכתב על ידי ה-Python של הסביבה שלכם.

נסו מתוך `~/proj`: `.venv/bin/python -c 'import sys; print(sys.prefix)'` מדפיס את הנתיב של הסביבה.

רמז: כל Python, זה של המערכת וזה שב-`.venv/bin`, יודע איפה הוא גר, ו-`report.py` רושם את זה. הבדיקה קוראת את `report.txt` וגם מסתכלת בתוך `~/proj/.venv`. אם הרצתם את הסקריפט לפני שהסביבה קיימת, או עם `python3` רגיל, הדוח יגלה את זה, ואפשר למחוק את `report.txt` ולהריץ שוב.
