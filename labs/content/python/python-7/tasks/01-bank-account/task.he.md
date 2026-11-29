# חשבון בנק

כתבו קובץ Python בשם `~/bank.py` עם class בשם `BankAccount` ששומר על הכסף שלו.

1. `BankAccount(balance=0)` יוצר חשבון. ה-`balance` ההתחלתי הוא מספר שלם, ו-`0` כשלא מציינים אותו.
2. `deposit(amount)` מוסיף `amount` לחשבון.
3. `withdraw(amount)` מוציא `amount`. מותר למשוך את כל היתרה, אבל לא יותר ממנה.
4. `balance` נותן את המספר הנוכחי: `acct.balance`. הוא לקריאה בלבד: `acct.balance = 1000000` חייב לזרוק `AttributeError`, כך שהדרך היחידה לשנות את הכסף היא `deposit` ו-`withdraw`.

`amount` חייב להיות גדול מאפס. `deposit` ו-`withdraw` זורקים `ValueError` על סכום של אפס או פחות, ו-`withdraw` זורק `ValueError` כשאין בחשבון מספיק כסף. קריאה שנדחתה לא משנה כלום.

נסו:

```python
acct = BankAccount(100)
acct.deposit(50)
acct.withdraw(30)
print(acct.balance)
```

הריצו מתיקיית הבית עם `python3 -i bank.py`, או כתבו את השורות בקובץ בדיקה שמתחיל ב-`from bank import BankAccount`.

רמז: שמרו את המספר ב-attribute שמתחיל בקו תחתון, למשל `self._balance`, ותנו ל-class מתודה בשם `balance` עם `@property`.
