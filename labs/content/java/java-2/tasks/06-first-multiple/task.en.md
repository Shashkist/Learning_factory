# Find the first multiple of 7

A starter program waits for you in `~/search/Main.java`. It reads a list of whole numbers from the command line and should print the first one that is a multiple of 7, and nothing else.

1. `java Main 3 8 14 20 22` prints `14`.
2. `java Main 21 14` prints `21`. The `14` is also a multiple of 7, but it comes later, so it is not printed.
3. When no number is a multiple of 7, it prints `none`: `java Main 1 2 3` prints `none`.

Right now the starter prints every multiple of 7 and never prints `none`. Make it stop at the first one, and say `none` when it found nothing.

To try it:

```bash
cd ~/search
javac Main.java
java Main 3 8 14 20 22
```

Use `nano Main.java` to edit the file. Remember to run `javac` again after every change.
