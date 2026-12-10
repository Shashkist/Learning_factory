# Solution

```java
public class Main {
    public static void main(String[] args) {
        int a = Integer.parseInt(args[0]);
        int b = Integer.parseInt(args[1]);
        System.out.println((double) a / b);
    }
}
```

## Why it works

Both `a` and `b` are `int`, so `a / b` is an integer division: Java divides and throws the decimals away. That is why `7 / 2` gave `3`.

The `(double)` in front of `a` is a cast. It makes Java treat `a` as a number with decimals. Once one side of the `/` is a `double`, Java does the whole division with decimals, so you get `3.5`. A whole result such as `10 / 5` is printed as `2.0`, because the result is a `double`.

The order matters: the cast belongs to `a` alone and happens before the division. Writing `(double) (a / b)` would be too late, because the decimals are already gone.
