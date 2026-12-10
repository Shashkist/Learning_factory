# Solution

```java
public class Main {
    public static void main(String[] args) {
        int n = Integer.parseInt(args[0]);
        for (int i = 1; i <= n; i++) {
            if (i % 15 == 0) { System.out.println("FizzBuzz"); }
            else if (i % 3 == 0) { System.out.println("Fizz"); }
            else if (i % 5 == 0) { System.out.println("Buzz"); }
            else { System.out.println(i); }
        }
    }
}
```

## Why it works

The `for` line starts `i` at 1 and repeats while `i <= n`. With `<=` the last round is the one where `i` equals `n`, so `Main 5` counts all the way to 5. With `<` it would stop at 4: that is the off by one from the theory.

In every round, Java walks down the `if` and `else if` chain and runs only the first block whose condition is true. A number is a multiple of 3 when `i % 3` is 0, and the same idea works for 5. A multiple of both 3 and 5 is a multiple of 15, and that question comes first. If `i % 3 == 0` came first, then 15 would print `Fizz` and Java would never reach the other questions.

The last `else` catches every number that is not a multiple of 3 or 5, and prints it as it is. When `n` is 0, the condition `1 <= 0` is false at once, so the loop runs zero rounds and nothing is printed.
