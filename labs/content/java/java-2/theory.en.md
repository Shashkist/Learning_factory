# Decisions and loops

A program that always does the same thing is not very useful. Real programs choose ("is the customer a child? then the ticket is cheaper") and repeat ("do this for every item in the basket"). In this lesson you learn the words for both: `if`, `switch`, and the loops `for` and `while`.

From lab java-1 you already know how to compile and run a program: `javac Main.java`, then `java Main 7 2`. The words you type after `Main` arrive in the program as `args`, and `Integer.parseInt(args[0])` turns the first word into an `int`. You will use these again today. As in java-1, you can try the short snippets below in `jshell`.

## What it is

### if and else: a fork in the road

Picture a fork in the road with a sign. If the sign says "open", you go left. Otherwise you go right. In Java the sign is a **condition**: a question with a `true` or `false` answer (the `boolean` from java-1). Comparisons make such answers: `==` (equal), `!=` (not equal), `<`, `>`, `<=` (smaller or equal), `>=`. You can join two conditions with `&&` ("and") and `||` ("or").

```java
int age = 15;
if (age < 12) {
    System.out.println("child ticket");
} else if (age >= 12 && age < 18) {
    System.out.println("youth ticket");
} else {
    System.out.println("full price");
}
```

This prints `youth ticket`. Java tests the conditions from the top and runs only the first block whose condition is `true`. The code between `{` and `}` is called a **block**. The `else` block runs when none of the conditions was `true`.

### switch: a menu with a code for every dish

When one value decides everything, a long `else if` chain is tiring to read. A `switch` is like a menu: you give a number, and the kitchen jumps straight to that line. Each line is a `case`, and `default` is the line for "anything else".

```java
int day = 6;
switch (day) {
    case 6:
    case 7:
        System.out.println("weekend");
        break;
    case 1:
        System.out.println("first day of the week");
        break;
    default:
        System.out.println("a normal day");
}
```

This prints `weekend`. The word `break` leaves the `switch`. Cases 6 and 7 have no code between them, so both share the code below them. That form is called the **classic switch**.

### The switch expression: the arrow form

Java 14 added a shorter form that uses `->`. It gives back a value, so you can store it in a variable. It has no `break`, and one case never runs into the next.

```java
int day = 6;
String kind = switch (day) {
    case 6, 7 -> "weekend";
    case 1 -> "first day of the week";
    default -> "a normal day";
};
System.out.println(kind);
```

This prints `weekend`. With a switch that gives back a value, `default` is required, so that every number has an answer.

### Loops: laps around a track

A **loop** repeats a block of code. Think of laps around a running track: you start, you run a lap, you check "have I run enough?", and you either run again or stop. One lap is called a **round** (or iteration).

`while` checks the condition before every round and repeats while it is `true`:

```java
int n = 10;
while (n > 3) {
    n = n - 4;
}
System.out.println(n);
```

The rounds change `n` from 10 to 6 to 2, and then the condition `n > 3` is `false`, so the loop ends. This prints `2`.

`for` puts the counter in one line: where it starts, the condition, and how it changes after each round. It is the loop you use when you know how many rounds you want.

```java
for (int i = 1; i <= 3; i++) {
    System.out.println("round " + i);
}
```

This prints `round 1`, `round 2`, `round 3`. The `i++` means "add 1 to `i`". Here `i <= 3` means the last round is the one where `i` is 3.

The **enhanced for** (also called for-each) visits every item of an array, one per round, with no counter. The words you typed after `java Main` are a row of words (an array, lab 3), `args`. Put this in `Main.java`, compile it and run `java Main one two three`:

```java
public class Main {
    public static void main(String[] args) {
        for (String word : args) {
            System.out.println(word);
        }
    }
}
```

It prints each word on its own line. Read the line as "for every `String word` in `args`". The colon is the word "in".

Two words change a loop from the inside. `break` ends the whole loop at once. `continue` ends only the current round and goes to the next one:

```java
for (int i = 1; i <= 5; i++) {
    if (i == 2) {
        continue;
    }
    if (i == 4) {
        break;
    }
    System.out.print(i);
}
```

This prints `13`. For `i` equal to 2 the round is skipped, and at 4 the loop ends. `System.out.print` is `println` without the line break at the end.

## Why it exists

Without decisions, a program is a straight road: every run does the same. Without loops, you would have to write the same line a thousand times for a thousand items, and you would not know the number of items when you write the program. Decisions let the program react to its input, and loops let a few lines of code deal with any amount of data.

`switch` exists because choosing between many fixed values with `else if` repeats the same question again and again. The arrow form exists because the classic form is easy to get wrong, as the first mistake below shows.

## The common mistakes

None of these three gets a message from the compiler. The program runs and gives a wrong answer.

### Mistake 1: a missing break (fall-through)

In a classic switch, Java jumps to the matching `case` and then keeps going down through every line below it, until it meets a `break`. This is called **fall-through**. It is like a row of dominoes: the first one falls and knocks over all the others.

```java
int x = 2;
switch (x) {
    case 1:
        System.out.print("a");
    case 2:
        System.out.print("b");
    case 3:
        System.out.print("c");
        break;
    default:
        System.out.print("d");
}
```

This prints `bc`, not only `b`. Case 2 has no `break`, so it falls into case 3, which has one. Add a `break` at the end of every case, or use the arrow form, where this cannot happen.

### Mistake 2: off by one

A fence with 10 posts has only 9 gaps between them. In the same way, `i < 5` and `i <= 5` look almost the same, but they give 5 rounds and 6 rounds when `i` starts at 0. Ask yourself: "should the last number be included?". If you want to count from 1 to `n`, the condition is `i <= n`.

### Mistake 3: a loop that never ends

```java
int n = 10;
while (n > 3) {
    System.out.println(n);
}
```

Nothing here changes `n`, so the condition stays `true` forever and the program prints `10` without stopping. In a `while` loop, make sure that something in the block gets the condition closer to `false`. If it happens in the terminal, press Ctrl+C to stop the program.

## In this lab

You will write three programs: a counting game with `for`, a calendar with a `switch`, and a search with the enhanced `for` and `break`. Between them there are short quizzes about loops and `switch`. Each program reads its input from the command line, and a starter file is waiting for you.
