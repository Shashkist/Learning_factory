# פתרון

```bash
jq . ~/app/settings.json
sed -i 's/"workers": 4$/"workers": 4,/' ~/app/settings.json
jq . ~/app/settings.json
```

ה-`jq` הראשון מדפיס שגיאת פענוח, למשל `Expected separator between values at line 4, column 3`. המפענח הגיע לשורה 4 (`"log_level"`) ומצא מפתח חדש במקום פסיק. כלומר הטעות בשורה שלפני: בסוף `"workers": 4` חסר פסיק. ב-JSON אחרי כל זוג חוץ מהאחרון צריך פסיק.

פקודת ה-`sed` מוסיפה את הפסיק. אפשר גם לפתוח את הקובץ עם `nano ~/app/settings.json` ולהקליד אותו. ה-`jq .` השני מדפיס את כל הקובץ בצורה יפה: זה אומר שהוא תקין עכשיו.

מתקנים רק את התחביר. ארבע ההגדרות חייבות לשמור על הערכים: `orders`, `4`, `info` ו-`false`.
