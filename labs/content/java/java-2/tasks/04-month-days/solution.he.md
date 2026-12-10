# פתרון

```java
public class Main {
    public static void main(String[] args) {
        int month = Integer.parseInt(args[0]);
        switch (month) {
            case 1: case 3: case 5: case 7: case 8: case 10: case 12:
                System.out.println(31); break;
            case 2:
                System.out.println(28); break;
            case 4: case 6: case 9: case 11:
                System.out.println(30); break;
            default:
                System.out.println("invalid");
        }
    }
}
```

## למה זה עובד

‏`switch` קלאסי קופץ ל-`case` המתאים ואז ממשיך להריץ כל שורה שמתחתיו עד שהוא פוגש `break`. זו נפילה. בתוכנית ההתחלה לא היה `break`, ולכן חודש 1 הדפיס `31`, אחר כך `28`, אחר כך `30`, אחר כך `invalid`: כל הדומינו נפלו.

ה-`break` אחרי כל קבוצה גורם ל-Java לצאת מה-`switch` ברגע שהתשובה הודפסה. המקרים שרשומים זה ליד זה (`case 1: case 3:`) נועדו ליפול בכוונה: כולם חולקים את הקוד שמתחתיהם, ולכן שבעה חודשים חולקים `println(31)` אחד.

ה-`default` הוא השורה לכל מספר שאין לו `case`, ולכן 13 ו-0 מדפיסים `invalid`. הוא השורה האחרונה, ולכן אין צורך ב-`break`.
