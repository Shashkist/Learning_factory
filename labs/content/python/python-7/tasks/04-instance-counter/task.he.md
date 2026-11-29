# סופרים מבקרים

כתבו קובץ Python בשם `~/counter.py` עם class בשם `Visitor` שסופר כמה מבקרים נוצרו אי פעם.

1. `Visitor(name)` שומר את השם ב-`.name`.
2. `Visitor.count` הוא מספר ששייך ל-class עצמו. הוא `0` לפני שנוצר מבקר כלשהו, והוא עולה באחד בכל פעם שנוצר `Visitor`.
3. כל המבקרים רואים את אותו מספר: `v.count` ו-`Visitor.count` תמיד שווים.

נסו:

```python
print(Visitor.count)
a = Visitor("Dana")
b = Visitor("Omer")
print(Visitor.count, a.count, b.count)
```

זה מדפיס `0` ואחר כך `2 2 2`.

רמז: שם שנכתב בגוף ה-class, מחוץ לכל המתודות, שייך ל-class. בתוך `__init__` אפשר להגיע אליו דרך שם ה-class: `Visitor.count`.
