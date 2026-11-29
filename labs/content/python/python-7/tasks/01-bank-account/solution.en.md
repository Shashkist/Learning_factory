# Solution

```bash
cat > ~/bank.py <<'EOS'
class BankAccount:
    def __init__(self, balance=0):
        self._balance = balance

    @property
    def balance(self):
        return self._balance

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("the amount must be positive")
        self._balance += amount

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("the amount must be positive")
        if amount > self._balance:
            raise ValueError("not enough money")
        self._balance -= amount
EOS
cd ~ && python3 -c "from bank import BankAccount; a = BankAccount(100); a.deposit(50); a.withdraw(30); print(a.balance)"
```

The money lives in `self._balance`. The leading underscore is a promise between programmers: "this is internal, use the methods". `@property` turns the method `balance` into something you read without parentheses, and because there is no setter, `acct.balance = 10` raises `AttributeError`. That is encapsulation: the class decides how its data may change.

Every method checks its input first and raises `ValueError` before it touches `self._balance`, so a refused call leaves the account as it was. `amount > self._balance` is false when the amount equals the balance, so withdrawing everything works.
