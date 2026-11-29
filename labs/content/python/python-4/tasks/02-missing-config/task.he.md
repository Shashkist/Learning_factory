# קובץ הגדרות שאולי חסר

בתיקיית הבית שלכם יש קובץ הגדרות קטן, `~/app.conf`, עם כמה שורות של `key=value`. כתבו סקריפט Python בשם `~/read_config.py` שמקבל שם של קובץ משורת הפקודה ומציג את השורה הראשונה של הקובץ.

1. `python3 read_config.py app.conf` מדפיס את השורה הראשונה של `app.conf`, בלי תו שורה חדשה בסוף.
2. כשהקובץ לא קיים, למשל `python3 read_config.py missing.conf`, הסקריפט מדפיס בדיוק `missing config` ושום דבר אחר, בלי traceback.
3. בשני המקרים הסקריפט מסתיים כרגיל, בקוד יציאה 0, ולא כותב כלום ל-stderr.

הסקריפט צריך לעבוד עם כל שם קובץ, לא רק עם `app.conf`.

נסו מתיקיית הבית: `python3 read_config.py app.conf` ואחר כך `python3 read_config.py missing.conf`

רמז: פתיחת קובץ שלא קיים גורמת ל-Python לזרוק `FileNotFoundError`. טפלו בשגיאה הזאת עם `try` ו-`except`, ותנו לסקריפט להסתיים כרגיל.
