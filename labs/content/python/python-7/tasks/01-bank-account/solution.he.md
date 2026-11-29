# פתרון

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

הכסף נשמר ב-`self._balance`. קו תחתון בהתחלה הוא הסכמה בין מתכנתים: "זה פנימי, תשתמשו במתודות". `@property` הופך את המתודה `balance` למשהו שקוראים בלי סוגריים, ומכיוון שאין setter, הפקודה `acct.balance = 10` זורקת `AttributeError`. זו encapsulation: ה-class מחליט איך אפשר לשנות את הנתונים שלו.

כל מתודה בודקת קודם את הקלט וזורקת `ValueError` לפני שהיא נוגעת ב-`self._balance`, ולכן קריאה שנדחתה משאירה את החשבון כמו שהיה. התנאי `amount > self._balance` לא מתקיים כשהסכום שווה ליתרה, ולכן אפשר למשוך הכול.
