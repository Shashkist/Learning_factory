# פתרון

```java
public class Book {
    private String title;
    private int pages;

    public Book(String title, int pages) {
        this.title = title;
        this.pages = pages;
    }

    public String getTitle() { return title; }
    public int getPages() { return pages; }

    @Override
    public String toString() {
        return title + " (" + pages + " pages)";
    }
}
```

## למה זה עובד

שני השדות הם הקופסאות עם התווית שכל ספר נושא. הם `private`, ולכן קוד מחוץ למחלקה לא יכול לשנות אותם: ‏`Main` צריכה לבקש דרך `getTitle()` ו-`getPages()`, ואלה רק מחזירות את מה ששמור. זו הכמסה, קופסת זכוכית עם דלפק קבלה.

הבנאי רץ פעם אחת, כש-`Main` כותבת `new Book(args[0], Integer.parseInt(args[1]))`. הפרמטרים שלו נקראים כמו השדות, ולכן בתוכו `title` לבדו הוא הפרמטר. השורה `this.title = title;` אומרת "העתק את הפרמטר לשדה שלי", וכך גם לעמודים. בלי `this.` הפרמטר היה מועתק לעצמו והשדות היו נשארים `null` ו-`0`, והספר היה מדפיס `null (0 pages)` בלי שום שגיאה.

‏`println(book)` לא יודעת להציג `Book`, ולכן היא קוראת ל-`toString()`. זו שלנו בונה את הטקסט מהשדות: הכותרת, רווח, סוגר, העמודים, רווח והמילה `pages`. מכיוון שהיא קוראת את השדות ולא מילים קבועות, היא עובדת לכל ספר, גם קצר כמו `Ab 7` וגם `Dune 412`. העמודים מודבקים כמו שהם, ולכן 7 נשאר `7` ולא נהיה `007`. לכל ספר יש כותרת ועמודים משלו כי השדות אינם `static`: שני ספרים אף פעם לא דורסים זה את זה.
