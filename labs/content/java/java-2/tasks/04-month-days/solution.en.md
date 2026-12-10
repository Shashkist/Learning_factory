# Solution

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

## Why it works

A classic `switch` jumps to the matching `case` and then keeps running every line below it until it meets a `break`. That is fall-through. In the starter there was no `break`, so month 1 printed `31`, then `28`, then `30`, then `invalid`: the dominoes all fell.

The `break` after each group makes Java leave the `switch` as soon as the answer is printed. The cases listed side by side (`case 1: case 3:`) are meant to fall through on purpose: they all share the code below them, so seven months share one `println(31)`.

The `default` is the line for every number that matches no `case`, so 13 and 0 print `invalid`. It is the last line, so it needs no `break`.
