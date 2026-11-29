# פתרון

```bash
ss -ltnp 'sport = :5050'
pkill batch-sync
~/orders/start.sh
curl -s http://127.0.0.1:5050/ > ~/orders-reply.txt
cat ~/orders-reply.txt
```

הפקודה `ss -ltnp` נותנת את שם המחזיק בפורט `5050`: `batch-sync`. הפקודה `pkill batch-sync` עוצרת אותו (גם `kill PID` עם ה-PID מ-`ss` עושה את זה). רק אז `~/orders/start.sh` יכול לתפוס את הפורט: כל עוד הפורט תפוס, הסקריפט מדפיס `Address already in use` ויוצא עם שגיאה, כמו שהלוג אמר.

כש-`orders` עונה, `curl -s` מביא את הדף שלו, שמתחיל ב-`orders ok` ומכיל קוד ש-setup בחר באקראי. הבדיקה שואלת את השירות שוב ומשווה את הקובץ לדף שהיא מקבלת עכשיו, ולכן הקובץ חייב להיות עותק של הדף האמיתי: עותק ישן, דף של שרת אחר או `orders ok` שנכתב ביד, כולם נכשלים. עם `curl -i` הקובץ יכלול גם את כותרות ה-HTTP, ולכן לא יהיה שווה לדף.
