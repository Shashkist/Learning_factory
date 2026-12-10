# Solution

```java
public class Main {
    public static void main(String[] args) {
        int a = Integer.parseInt(args[0]);
        int b = Integer.parseInt(args[1]);
        long sum = (long) a + b;
        System.out.println(sum);
    }
}
```

## Why it works

An `int` is a box of a fixed size. The biggest number it holds is `2147483647`. When `a + b` is two `int` values, Java does the adding inside that small box, and a result that is too big wraps around to a negative number, with no error. That is overflow.

The `(long)` in front of `a` turns `a` into a `long`, a much bigger box. When one side of the `+` is a `long`, Java does the whole addition as `long`, so there is room for `4000000000`.

The cast must come before the adding. If you only write `long sum = a + b;`, the addition is still done with `int` values, and the wrapped-around result is just moved into the bigger box.
