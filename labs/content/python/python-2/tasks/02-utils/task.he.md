# פונקציות משלנו

כתבו קובץ Python בשם `~/utils.py` עם שלוש פונקציות. כל אחת חייבת לעשות `return` לתוצאה (לא `print`).

1. `is_even(n)` מחזירה `True` אם `n` זוגי ו-`False` אחרת. `is_even(4)` היא `True`. גם אפס ומספרים שליליים נספרים.
2. `factorial(n)` מחזירה את `n!`, המכפלה `1 * 2 * ... * n`. `factorial(5)` היא `120`, ו-`factorial(0)` היא `1`.
3. `count_vowels(s)` מחזירה כמה מהאותיות `a`, `e`, `i`, `o`, `u` יש בטקסט, באותיות גדולות או קטנות. `count_vowels("hello")` היא `2`. האות `y` אינה תנועה.

נסו: `cd ~ && python3 -c "import utils; print(utils.factorial(5))"`.

רמז: פונקציה מתחילה ב-`def name(parameter):` ומסיימת את העבודה שלה עם `return value`.
