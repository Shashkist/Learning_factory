# פתרון

```java
public class Coffee implements Priced {
    private final int shots;

    public Coffee(int shots) {
        this.shots = shots;
    }

    @Override
    public int priceInCents() {
        return 300 + 50 * shots;
    }

    @Override
    public String label() {
        return "Coffee with " + shots + " shots, " + Priced.super.label();
    }
}
```

## למה זה עובד

‏`implements Priced` היא הבטחה: למחלקה הזו יש את כל מה שהממשק מבקש. המתודה היחידה של `Priced` בלי גוף היא `priceInCents()`, ולכן `Coffee` חייבת לכתוב אותה, והיא עושה זאת: 300 ועוד 50 לכל אחד מהשוטים שלה עצמה. השוטים נמצאים בשדה `private`, אחד לכל קפה, ולכן קפה עם 2 שוטים עולה 400 וקפה עם 5 שוטים עולה 550.

ל-`label()` כבר יש גוף בממשק, גוף של default. מחלקה יכולה להשתמש בו כמו שהוא, או לדרוס אותו. כאן אנחנו דורסים: אותו שם ואותם פרמטרים, עם `@Override` מלמעלה, ולכן עבור `Coffee` Java מריצה את הגרסה שלנו. בתוכה, `Priced.super.label()` מריצה את הגרסה של הממשק עצמו עבור הקפה הזה. הגרסה הזו קוראת ל-`priceInCents()`, שהיא המחיר של הקפה הזה, ובונה `Price: 400 cents`. אנחנו רק שמים `Coffee with 2 shots, ` לפניה, כך שטקסט המחיר נכתב פעם אחת, בממשק.

‏`Main` מחזיקה את הקפאים במערך של `Priced`, וזה שוב פולימורפיזם: המשתנה אומר `Priced`, ו-Java מריצה את הגרסאות של `Coffee`. השורה האחרונה באה מהמתודה הסטטית `Priced.free()`. מתודה סטטית של ממשק שייכת לממשק, ולכן קוראים לה עם שם הממשק ובלי אובייקט, והיא נותנת פריט שעולה 0.
