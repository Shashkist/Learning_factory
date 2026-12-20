# Solution

```java
public class Main {
    public static void main(String[] args) {
        int total = 0;
        for (int i = 0; i < args.length; i++) {
            total += Integer.parseInt(args[i]);
        }
        System.out.println(total);
    }
}
```

## Why it works

The `total` box starts at 0, like an empty receipt. The loop visits every place of `args`: `i` starts at 0, which is the first word, and `i < args.length` keeps going until the last one. With `<=` the loop would try to read a word that does not exist and crash, and with `i` starting at 1 it would skip the first number.

The words in `args` are text. `Integer.parseInt(args[i])` reads one word and gives back the whole number it spells, including a negative number like `-5` and a number with several digits like `120`. If you added the words themselves, Java would glue them side by side, and `1 2 3` would give `123` instead of `6`.

The line `total += ...` means "add this number to the total". It runs once per word, so after the last round `total` holds the sum of all of them. The `println` stands after the closing brace of the loop, so the program prints once, and only the final total. With a single argument the loop simply runs one round, and `java Main 7` prints `7`.
