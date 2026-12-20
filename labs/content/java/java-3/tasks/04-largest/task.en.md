# Find the largest number

A starter program waits for you in `~/largest/Main.java`. It should print the largest of the whole numbers typed after `java Main`, on one line, and nothing else.

1. `java Main 3 9 4` prints `9`.
2. `java Main 9 10 4` prints `10`. Compare numbers, not text.
3. `java Main -5 -2 -9` prints `-2`. Numbers can be negative.
4. `java Main 5` prints `5`. There can be any amount of numbers, but there is always at least one.

The starter already has the shape of the solution. `main` puts the numbers in an `int[]` array and prints what the method `largest` returns, but the method always returns `0` and the array is never filled. Do two things:

1. Fill the `numbers` array with the numbers from `args`.
2. Make `largest` return the largest number of its array.

To try it:

```bash
cd ~/largest
javac Main.java
java Main 3 9 4
```

Use `nano Main.java` to edit the file. Remember to run `javac` again after every change.
