# A sum that does not overflow

A starter program waits for you in `~/bigsum/Main.java`. It reads two whole numbers from the command line and prints their sum. It works for small numbers, but not for big ones.

1. `java Main 1 2` prints `3`, and `java Main -5 3` prints `-2`.
2. `java Main 2147483647 1` prints `2147483648`.
3. `java Main 2000000000 2000000000` prints `4000000000`.

Run the starter with the big numbers and look at what it prints. Then fix it, so the sum is right for every pair.

To try it:

```bash
cd ~/bigsum
javac Main.java
java Main 2147483647 1
```

Use `nano Main.java` to edit the file. Remember to run `javac` again after every change.
