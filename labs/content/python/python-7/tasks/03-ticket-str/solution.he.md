# פתרון

```bash
cat > ~/ticket.py <<'EOS'
class Ticket:
    def __init__(self, number, title, status="open"):
        self.number = number
        self.title = title
        self.status = status

    def __str__(self):
        return f"#{self.number} {self.title} [{self.status}]"
EOS
cd ~ && python3 -c "from ticket import Ticket; print(Ticket(7, 'Printer jams')); print(Ticket(12, 'No wifi', 'closed'))"
```

`__init__` שומר את הערכים על האובייקט, ו-`status="open"` הוא ערך ברירת מחדל, שבו משתמשים כשהקורא לא נותן ארגומנט שלישי. `print(t)` קורא ל-`str(t)`, ו-`str(t)` קורא ל-`__str__` של ה-class. המתודה חייבת לעשות `return` ל-string: `__str__` שרק מדפיסה מחזירה `None`, ו-`str(t)` נכשל עם `TypeError`. ה-f-string שם את שלושת ה-attributes בפורמט המדויק: `#`, המספר, רווח, הכותרת, רווח, וה-status בסוגריים מרובעים.
