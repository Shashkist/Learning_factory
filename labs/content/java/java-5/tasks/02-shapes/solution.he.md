# פתרון

```java
public class Rectangle extends Shape {
    private final int width;
    private final int height;

    public Rectangle(int width, int height) {
        super("Rectangle");
        this.width = width;
        this.height = height;
    }
    // ... המתודות בבלוק הבא
}
```

```java
// באותה מחלקה Rectangle:
    @Override
    public int area() {
        return width * height;
    }

    @Override
    public String describe() {
        return super.describe() + ", " + width + " by " + height;
    }
}
```

## למה זה עובד

‏`extends Shape` אומרת ש-`Rectangle` היא סוג של `Shape`: היא יורשת את `getName()` ואת `describe()`, ומבטיחה לכתוב את `area()` האבסטרקטית. בלי המתודה הזו המחלקה לא הייתה מתקמפלת.

ההורה שומר את השם בשדה private, ולכן ה-`Rectangle` לא יכול לגעת בו. בגלל זה הבנאי קורא ל-`super("Rectangle")` בשורה הראשונה שלו: הוא מעביר את השם למעלה, וההורה שומר אותו. אחר כך הבנאי שומר את הדברים החדשים, הרוחב והגובה, בשדות של המלבן עצמו, עם `this.` מלפנים כי לפרמטרים יש אותם שמות.

‏`area()` מחליפה את ההבטחה הריקה בכלל האמיתי, הרוחב כפול הגובה. ‏`describe()` היא דריסה: אותו שם ואותם פרמטרים כמו זו שב-`Shape`, ולכן עבור `Rectangle` Java מריצה את הגרסה הזו. בתוכה, `super.describe()` מריצה את הגרסה של ההורה, שבונה את `Rectangle with area 12` וקוראת ל-`area()` של המלבן הזה עצמו. אנחנו רק מוסיפים `, 3 by 4` בסוף, כך שלא כותבים את אותו טקסט פעמיים.

מכיוון ש-`Main` שומרת כל מלבן במערך של `Shape`, זה פולימורפיזם: המשתנה אומר `Shape`, אבל Java מסתכלת על האובייקט האמיתי ומריצה את הגרסאות של `Rectangle` ל-`area()` ול-`describe()`. השדות הם `private`, ולכן רק המחלקה מחליטה על הגדלים שלה, והם לא `static`, ולכן לכל מלבן יש גדלים משלו.
