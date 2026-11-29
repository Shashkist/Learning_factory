# פתרון

```bash
labctl start shop-metrics
cat /var/log/lab/shop-metrics.log
sudo sed -i 's/^port = 9000$/port = 9100/' /etc/lab/shop-metrics.conf
labctl start shop-metrics
curl http://127.0.0.1:9100/
curl http://127.0.0.1:9000/
```

ההפעלה הראשונה נכשלת, והלוג אומר למה: פורט `9000` כבר בשימוש. רק תוכנה אחת יכולה להאזין לפורט, ו-`shop-api` הגיע ראשון. אפשר גם לראות מי מחזיק פורט עם `ss -ltn`.

השירות שכבר רץ ומשרת לקוחות נשאר במקום, והחדש עובר. לכן משנים את שורת ה-`port` של `shop-metrics` ל-`9100` ומפעילים אותו. מכיוון שהוא מעולם לא רץ עם ההגדרות החדשות, `labctl start` מספיק (גם `labctl restart shop-metrics` עובד).

להזיז את `shop-api` במקום זה, או לעצור אותו כדי ש-`shop-metrics` ייקח את `9000`, מתקן את שורת הלוג אבל שובר את הלקוחות, ולכן זה לא תיקון. שתי פקודות ה-`curl` עונות עכשיו: `shop-metrics ok` על `9100` ו-`shop-api ok` על `9000`.
