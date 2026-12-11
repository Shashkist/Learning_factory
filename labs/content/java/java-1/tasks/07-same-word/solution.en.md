# Solution

```java
public class Main {
    public static void main(String[] args) {
        String a = args[0];
        String b = args[1];
        if (a.equals(b)) {
            System.out.println("same");
        } else {
            System.out.println("different");
        }
    }
}
```

## Why it works

`a == b` asks: "are `a` and `b` the very same object?". The two words from the command line are two separate objects, like two sheets of paper with the same writing. So the answer is no, even when the letters are the same.

`a.equals(b)` asks the question you meant: "are the letters the same, in the same order?". It compares the text letter by letter, so `java` and `java` are the same, and `dog` and `god` are different. It is also exact about capitals, so `java` and `Java` are different.

For numbers and other basic types `==` is right. For a `String`, and for objects in general, use `equals`.
