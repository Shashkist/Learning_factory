# Solution

```java
public class Main {
    public static void main(String[] args) {
        boolean found = false;
        for (String word : args) {
            int n = Integer.parseInt(word);
            if (n % 7 == 0) {
                System.out.println(n);
                found = true;
                break;
            }
        }
        if (!found) { System.out.println("none"); }
    }
}
```

## Why it works

The enhanced `for` visits the numbers one per round, in the order you typed them. A number is a multiple of 7 when `n % 7` is 0. In that round the program prints the number, writes down `found = true`, and runs `break`. The `break` ends the whole loop at once, so later multiples such as the `14` in `21 14` are never looked at. Without `break` the loop would go on and print them too, as the starter did.

The `found` box is the program's memory. It starts as `false` and turns `true` only when a multiple was printed. After the loop, `if (!found)` asks "was nothing found?" (the `!` means "not"), and only then prints `none`. The check cannot be inside the loop, because inside the loop Java has not yet seen the later numbers.
