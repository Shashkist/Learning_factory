# פתרון

```bash
curl -s -X POST -H 'Content-Type: application/json' -d '{"name": "tea-mug"}' http://127.0.0.1:5000/items | jq -r .id > ~/new-id.txt
```

השרת עונה `201 Created` ואת הפריט החדש, למשל `{"code": "LAB-1a2b3c4d", "id": 412, "name": "tea-mug"}`. `jq -r .id` שולף ממנו את ה-id כטקסט חשוף, ובקובץ נשמר המספר.

למה הניסיון הראשון נכשל? אם כתבתם רק `curl -X POST -d '{"name": "tea-mug"}' ...`, השרת ענה `415 Unsupported Media Type` ולא יצר כלום. כש-`curl` שולח גוף עם `-d`, הוא מסמן אותו כטופס web, `application/x-www-form-urlencoded`. ה-API קורא רק JSON והוא לא מנחש: גוף עם סימון אחר נדחה עם `415`. הסימון עובר בכותרת, ואתם קובעים אותו בעצמכם:

```
Content-Type: application/json
```

עם `-H 'Content-Type: application/json'` השרת יודע שהגוף הוא JSON. זו הטעות הנפוצה ביותר ב-API של JSON, וקוד הסטטוס אומר אותה: `415` פירושו "אני לא מקבל סוג כזה של גוף", ולכן מסתכלים קודם על הכותרת `Content-Type` ורק אחר כך על הגוף.
