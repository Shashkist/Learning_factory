# האם שתי המילים זהות?

תוכנית התחלה מחכה לכם ב-`~/sameword/Main.java`. היא קוראת שתי מילים משורת הפקודה, ועליה להדפיס `same` כששתיהן כתובות באותן אותיות באותו סדר, ו-`different` אחרת.

1. ‏`java Main java java` מדפיסה `same`.
2. ‏`java Main java Java` מדפיסה `different`, כי אות גדולה היא אות אחרת.
3. ‏`java Main cat dog` מדפיסה `different`.

כרגע תוכנית ההתחלה מדפיסה `different` עבור `java` ו-`java`. גלו למה ותקנו.

כך מנסים:

```bash
cd ~/sameword
javac Main.java
java Main java java
```

משתמשים ב-`nano Main.java` כדי לערוך את הקובץ. אל תשכחו להריץ `javac` שוב אחרי כל שינוי.
