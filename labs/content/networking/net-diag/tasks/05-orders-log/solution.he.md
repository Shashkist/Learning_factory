# פתרון

```bash
cat /var/log/lab-diag/orders.log
ss -ltnp 'sport = :5050'
ss -H -ltnp 'sport = :5050' | grep -o '(("[^"]*"' | tr -d '("' > ~/blocker.txt
cat ~/blocker.txt
```

הלוג אומר `bind 127.0.0.1:5050 failed: [Errno 98] Address already in use`. השירות לא הצליח לעלות כי תהליך אחר כבר מחזיק בפורט. לפורט יכול להיות רק מאזין אחד.

הלוג לא אומר מי התהליך האחר. `ss -ltnp 'sport = :5050'` כן אומר: בסוף השורה, `users:(("batch-sync",pid=...))`. השם שבין המרכאות הוא התשובה. זה לא `orders`, כי `orders` הוא השירות שלא הצליח לעלות.
