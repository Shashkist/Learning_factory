# פתרון

```bash
cat > ~/animals.py <<'EOS'
class Animal:
    def __init__(self, name):
        self.name = name

    def speak(self):
        return "..."


class Dog(Animal):
    def speak(self):
        return "Woof!"


class Cat(Animal):
    def speak(self):
        return "Meow!"
EOS
cd ~ && python3 -c "from animals import Dog, Cat, Animal; print(Dog('Rex').speak(), Cat('Tom').speak(), Animal('x').speak())"
```

`class Dog(Animal):` אומר "Dog הוא Animal". ל-`Dog` אין `__init__` משלו, ולכן Python מוצא את זה של `Animal` ו-`Dog("Rex").name` עובד. `speak` נכתבת שוב ב-`Dog` וב-`Cat`: זה overriding. Python מחפש מתודה קודם ב-class של האובייקט עצמו ורק אחר כך אצל ההורה, ולכן `Dog` אומר `Woof!`, `Cat` אומר `Meow!`, ו-`Animal` רגיל עדיין אומר `...`.
