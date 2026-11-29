# Solution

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

`__init__` stores the values on the object, and `status="open"` is a default value, used when the caller gives no third argument. `print(t)` calls `str(t)`, and `str(t)` calls the class's `__str__`. The method has to `return` a string: a `__str__` that only prints returns `None`, and `str(t)` fails with a `TypeError`. The f-string puts the three attributes in the exact format: `#`, the number, a space, the title, a space, and the status in square brackets.
