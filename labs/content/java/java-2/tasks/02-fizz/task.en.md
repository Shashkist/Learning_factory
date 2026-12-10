# Count with a twist

A starter program waits for you in `~/fizz/Main.java`. It reads a number `n` from the command line and should print the numbers from 1 up to `n`, one per line, with three exceptions:

1. A multiple of 3 prints `Fizz` instead of the number.
2. A multiple of 5 prints `Buzz` instead of the number.
3. A multiple of both 3 and 5 prints `FizzBuzz`.

For example, `java Main 5` prints `1`, `2`, `Fizz`, `4`, `Buzz`, each on its own line. `java Main 0` prints nothing.

Right now the starter prints every number as it is. Add the decisions.

To try it:

```bash
cd ~/fizz
javac Main.java
java Main 15
```

Use `nano Main.java` to edit the file. Remember to run `javac` again after every change.
