# A bank account

Write a Python file `~/bank.py` with a class `BankAccount` that keeps its money safe.

1. `BankAccount(balance=0)` makes an account. The start `balance` is a whole number, and `0` when it is left out.
2. `deposit(amount)` adds `amount` to the account.
3. `withdraw(amount)` takes `amount` out. You may withdraw the whole balance, but not more than that.
4. `balance` gives the current number: `acct.balance`. It is read-only: `acct.balance = 1000000` must raise `AttributeError`, so the only way to change the money is `deposit` and `withdraw`.

An `amount` must be more than zero. `deposit` and `withdraw` raise `ValueError` for an amount of zero or less, and `withdraw` raises `ValueError` when the account does not hold enough money. A refused call changes nothing.

Try it:

```python
acct = BankAccount(100)
acct.deposit(50)
acct.withdraw(30)
print(acct.balance)
```

Run it from your home folder with `python3 -i bank.py`, or put the lines in a test file that starts with `from bank import BankAccount`.

Hint: keep the number in an attribute that starts with an underscore, for example `self._balance`, and give the class a `balance` method marked with `@property`.
