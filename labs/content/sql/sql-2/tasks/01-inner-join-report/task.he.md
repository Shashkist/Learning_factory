# דוח: לקוחות והזמנות שלהם

במסד הנתונים `~/shop.db` יש את הטבלאות `customers` (`id`, `name`, `city`) ו-`orders` (`id`, `customer_id`, `total`). כל הזמנה מצביעה על הלקוח שלה: `orders.customer_id` הוא ה-`id` של שורה ב-`customers`.

בנו דוח עם `INNER JOIN` בין `customers` ל-`orders`: לכל הזמנה, ה-`name` של הלקוח וה-`total` של ההזמנה. כתבו אותו לקובץ `~/report.txt`: שורה אחת לכל הזמנה (10 שורות), השם והסכום בכל סדר. שורת כותרת אחת מותרת.

אל תשנו את הנתונים ב-`shop.db`.

רמז: `SELECT c.name, o.total FROM customers c INNER JOIN orders o ON ...`, ושולחים את הפלט לקובץ עם `>`.
