# Add up the arguments

A starter program waits for you in `~/sumargs/Main.java`. It should add up all the whole numbers typed after `java Main` and print the total on one line, and nothing else.

1. `java Main 1 2 3` prints `6`.
2. `java Main 10 20 12` prints `42`. Numbers can have more than one digit.
3. `java Main -5 8` prints `3`. Numbers can be negative.
4. `java Main 7` prints `7`. There can be any amount of numbers, but there is always at least one.

Right now the starter prints `0` whatever you type. Read the numbers from `args`, turn each one into an `int`, and add them up.

To try it:

```bash
cd ~/sumargs
javac Main.java
java Main 1 2 3
```

Use `nano Main.java` to edit the file. Remember to run `javac` again after every change.
