#!/bin/sh
cat > ~/ticket.py <<'EOS'
class Ticket:
    def __init__(self, number, title, status="open"):
        self.number = number
        self.title = title
        self.status = status

    def __str__(self):
        return f"#{self.number} {self.title} [{self.status}]"
EOS
