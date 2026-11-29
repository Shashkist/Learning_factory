# Solution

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

`class Dog(Animal):` means "a Dog is an Animal". `Dog` has no `__init__` of its own, so Python finds the one in `Animal` and `Dog("Rex").name` works. `speak` is written again in `Dog` and in `Cat`: that is overriding. Python looks for a method in the object's own class first and only then in the parent, so a `Dog` says `Woof!`, a `Cat` says `Meow!`, and a plain `Animal` still says `...`.
