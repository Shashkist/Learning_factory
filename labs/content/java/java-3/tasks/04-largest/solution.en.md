# Solution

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

## Why it works

`main` does the first job: it makes an array with one place for every argument (`new int[args.length]`) and fills place `i` with the whole number that `Integer.parseInt` reads from word `i`. Because the numbers are real `int`s, `10` is bigger than `9`. As text, `"9"` would come first, since Java compares text letter by letter.

The method `largest` does the second job. It is a contest: `best` is the champion, and it starts as `numbers[0]`, a number that really is in the array. That is why a list of only negative numbers works: a champion that started at 0 could never be beaten by `-2`. The loop starts at 1, because the champion already is the item at index 0. It stops at `i < numbers.length`, the last index, so the last number is looked at too and nothing past the end is read.

Whenever `numbers[i]` is bigger than `best`, it becomes the new champion. After the loop, `return best` hands the answer back to `main`, and `println` prints it. Remember the difference: the method only returns the value, and it is `main` that prints it. With one number the loop runs zero rounds, and the answer is that number.
