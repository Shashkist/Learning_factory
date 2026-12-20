# Numbered tickets

Two files wait for you in `~/ticket`. `Main.java` is given and you do not change it: it makes one ticket for each name typed after `java Main`, and then prints all the tickets. `Ticket.java` is a starter class with the gaps for you to fill.

```bash
java Main Dana Omer Noa
```

prints three lines:

```
Ticket #1 for Dana
Ticket #2 for Omer
Ticket #3 for Noa
```

Every ticket gets its own number. The first ticket of a run is number 1 and each new ticket gets the next one, however many tickets there are and whatever the owners are called. The counting starts again with every run of `Main`.

Right now the starter keeps nothing and prints as a code like `Ticket@1b6d3586`. Do these things in `Ticket.java`:

1. Add a **private static** counter that starts at 1. All the tickets share it.
2. Add a private field for the number and one for the owner, so that each ticket keeps its own.
3. In the constructor, keep the owner (the parameter is named like the field, so use `this.`), give the ticket the current number, and then move the counter on by one.
4. Add a `toString()` that returns `Ticket #`, the number, ` for ` and the owner. Mind the capital letter and the spaces.

To try it:

```bash
cd ~/ticket
javac *.java
java Main Dana Omer Noa
```

Use `nano Ticket.java` to edit the file. Remember to run `javac *.java` again after every change.
