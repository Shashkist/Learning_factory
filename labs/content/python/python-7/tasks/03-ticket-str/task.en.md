# A ticket that knows how to print itself

Write a Python file `~/ticket.py` with a class `Ticket` for a help desk.

1. `Ticket(number, title, status="open")` stores its three values in `.number`, `.title` and `.status`. When the status is left out it is `"open"`.
2. `str(ticket)`, and so `print(ticket)`, gives the text `#<number> <title> [<status>]`.

For example `Ticket(7, "Printer jams")` prints as `#7 Printer jams [open]`, and `Ticket(12, "No wifi", "closed")` prints as `#12 No wifi [closed]`.

Python calls the special method `__str__` when it needs the text of an object. It must `return` the text, not `print` it.

Try it:

```python
t = Ticket(7, "Printer jams")
print(t)
print(Ticket(12, "No wifi", "closed"))
```

Hint: without `__str__`, `print(t)` shows something like `<ticket.Ticket object at 0x7f...>`. An f-string is the easiest way to build the text: `f"#{self.number} ..."`.
