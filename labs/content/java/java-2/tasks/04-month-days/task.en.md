# How many days in the month?

A starter program waits for you in `~/months/Main.java`. It reads a month number from the command line and should print how many days that month has. Ignore leap years.

1. Months 1, 3, 5, 7, 8, 10 and 12 have 31 days, so `java Main 7` prints `31`.
2. Month 2 has 28 days, so `java Main 2` prints `28`.
3. Months 4, 6, 9 and 11 have 30 days, so `java Main 4` prints `30`.
4. Any other number is not a month: `java Main 13` prints `invalid`.

Each run prints one line only. Right now the starter prints several lines for most months. Run it with `java Main 1`, look at the output and find out why.

To try it:

```bash
cd ~/months
javac Main.java
java Main 1
```

Use `nano Main.java` to edit the file. Remember to run `javac` again after every change.
