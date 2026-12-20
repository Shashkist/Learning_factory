# פתרון

```java
public class Main {
    static int largest(int[] numbers) {
        int best = numbers[0];
        for (int i = 1; i < numbers.length; i++) {
            if (numbers[i] > best) { best = numbers[i]; }
        }
        return best;
    }

    public static void main(String[] args) {
        int[] numbers = new int[args.length];
        for (int i = 0; i < args.length; i++) { numbers[i] = Integer.parseInt(args[i]); }
        System.out.println(largest(numbers));
    }
}
```

## למה זה עובד

‏`main` עושה את העבודה הראשונה: היא יוצרת מערך עם מקום אחד לכל ארגומנט (`new int[args.length]`) וממלאת את מקום `i` במספר השלם ש-`Integer.parseInt` קוראת מהמילה ה-`i`. מכיוון שהמספרים הם `int` אמיתיים, ‏`10` גדול מ-`9`. כטקסט, `"9"` היה מנצח, כי Java משווה טקסט אות אחרי אות.

המתודה `largest` עושה את העבודה השנייה. זו תחרות: ‏`best` הוא האלוף, והוא מתחיל כ-`numbers[0]`, מספר שבאמת נמצא במערך. בגלל זה גם רשימה של מספרים שליליים עובדת: אלוף שהתחיל ב-0 לא היה אף פעם מפסיד ל-`-2`. הלולאה מתחילה ב-1, כי האלוף כבר הוא הפריט שבאינדקס 0. היא נעצרת ב-`i < numbers.length`, כלומר באינדקס האחרון, ולכן גם המספר האחרון נבדק ושום דבר אחרי הסוף לא נקרא.

בכל פעם ש-`numbers[i]` גדול מ-`best`, הוא נעשה האלוף החדש. אחרי הלולאה, ‏`return best` מחזירה את התשובה ל-`main`, וה-`println` מדפיס אותה. זכרו את ההבדל: המתודה רק מחזירה את הערך, ו-`main` היא שמדפיסה. כשיש מספר אחד הלולאה רצה אפס סיבובים, והתשובה היא המספר הזה.
