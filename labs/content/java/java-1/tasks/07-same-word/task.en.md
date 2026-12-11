# Are the two words the same?

A starter program waits for you in `~/sameword/Main.java`. It reads two words from the command line and should print `same` when they have the same letters in the same order, and `different` when they do not.

1. `java Main java java` prints `same`.
2. `java Main java Java` prints `different`, because a capital letter is a different letter.
3. `java Main cat dog` prints `different`.

Right now the starter prints `different` for `java` and `java`. Find out why and fix it.

To try it:

```bash
cd ~/sameword
javac Main.java
java Main java java
```

Use `nano Main.java` to edit the file. Remember to run `javac` again after every change.
