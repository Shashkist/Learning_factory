# חיות שמדברות

כתבו קובץ Python בשם `~/animals.py` עם שלושה classes. כלבים וחתולים הם חיות, ולכן הם יורשים מאותו הורה.

1. `Animal(name)` שומר את השם ב-`.name`. המתודה `speak()` שלו מחזירה את הטקסט `...`.
2. `Dog` יורש מ-`Animal`. ה-`speak()` שלו מחזיר `Woof!`.
3. `Cat` יורש מ-`Animal`. ה-`speak()` שלו מחזיר `Meow!`.

`speak()` מחזיר את הטקסט עם `return`. הוא לא מדפיס אותו.

נסו:

```python
rex = Dog("Rex")
print(rex.name, rex.speak())
print(Animal("Generic").speak())
```

רמז: `class Dog(Animal):` הופך את `Dog` לילד של `Animal`. הילד מקבל את `__init__` ואת `.name` בחינם, וכתיבת מתודה באותו שם בילד מחליפה את הגרסה של ההורה עבור ה-class הזה.
