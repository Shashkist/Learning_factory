# הרצה ירוקה

בתיקייה `~/trap` יש את `discount.py` עם `discount(price, percent)`, המחיר אחרי הורדה של `percent` אחוזים: `discount(200, 25)` היא 150, `discount(80, 0)` היא 80 ו-`discount(50, 100)` היא 0. יש שם גם את `test_discount.py`.

הריצו `pytest` בתיקייה `~/trap`: התוצאה ירוקה. האם `discount()` מוגנת בבדיקה הזאת?

החליפו את `~/trap/test_discount.py` בבדיקות (לפחות 2) שבאמת מגינות על `discount()`: אם מישהו שובר את הפונקציה, `pytest` חייב להפוך לאדום. הבדיקה מריצה את הבדיקות שלכם מול `discount.py` האמיתי ומול עותקים שבורים שלו. אל תשנו את `discount.py`.

רמז: שאלו מה קורה לבדיקות שלכם אם הגוף של `discount()` הופך ל-`return 0`.
