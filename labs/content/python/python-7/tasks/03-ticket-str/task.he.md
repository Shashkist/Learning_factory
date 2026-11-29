# כרטיס שיודע להדפיס את עצמו

כתבו קובץ Python בשם `~/ticket.py` עם class בשם `Ticket` לעמדת תמיכה.

1. `Ticket(number, title, status="open")` שומר את שלושת הערכים שלו ב-`.number`, ב-`.title` וב-`.status`. כשלא מציינים status, הוא `"open"`.
2. `str(ticket)`, ולכן גם `print(ticket)`, נותן את הטקסט `#<number> <title> [<status>]`.

לדוגמה `Ticket(7, "Printer jams")` מודפס כ-`#7 Printer jams [open]`, ו-`Ticket(12, "No wifi", "closed")` מודפס כ-`#12 No wifi [closed]`.

Python קורא למתודה המיוחדת `__str__` כשהוא צריך את הטקסט של אובייקט. היא חייבת לעשות `return` לטקסט, לא `print`.

נסו:

```python
t = Ticket(7, "Printer jams")
print(t)
print(Ticket(12, "No wifi", "closed"))
```

רמז: בלי `__str__`, הפקודה `print(t)` מציגה משהו כמו `<ticket.Ticket object at 0x7f...>`. f-string הוא הדרך הקלה לבנות את הטקסט: `f"#{self.number} ..."`.
