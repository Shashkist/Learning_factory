# Variables, types, operators and String

Every program works with values: a price, a name, a count. In this lesson you learn how Java keeps values, the basic kinds of values, and three classic traps that fool almost every beginner.

You can try every short example below in `jshell`. It is a tool that runs one line at a time and shows the result. Type `jshell` in the terminal, paste a line, and type `/exit` to leave.

## Your program and how to run it

A Java program lives in a file named `Main.java`. It holds `public class Main` (a class is a named group of code; more about classes below), and inside it a method (a named block of steps) called `main`: that is where the program starts. The compiler, `javac`, turns `Main.java` into a program the computer can run. Then `java Main 7` runs it. The words after `java Main` arrive in `args`, as text: `args[0]` is `"7"`. `Integer.parseInt` turns the text `"7"` into the whole number `7`, so you can calculate with it.

```java
public class Main {
    public static void main(String[] args) {
        int n = Integer.parseInt(args[0]);
        System.out.println(n + 1);
    }
}
```

In the terminal: `javac Main.java`, then `java Main 7`. It prints `8`. After every change to the file, run `javac` again.

## What it is

### A variable is a box with a label

A variable is a box with a label on it. The label is the name, and the box holds one value. In Java the box also has a **type**: a rule that says what kind of value may go inside. You write the type first, then the name, then the value:

```java
int age = 12;
double price = 19.99;
boolean ready = true;
char grade = 'A';
String name = "Java";
```

The five types you need today:

- `int` is a whole number, such as `12` or `-3`. It reaches from about minus two billion to plus two billion.
- `double` is a number with a decimal point, such as `19.99`.
- `boolean` is a yes or no answer. The only values are `true` and `false`.
- `char` is one single character. It goes in single quotes: `'A'`.
- `String` is text, any number of characters. It goes in double quotes: `"Java"`. A `String` is not a small basic type like the others. It is a **class**, a ready-made kind of **object**. An object is a thing in the program that holds some data and comes with its own tools. Those tools are called **methods**, and you call them with a dot: `name.length()` gives `4`.

### var: let Java work out the type

Writing the type is sometimes boring, because the value on the right already shows it. With `var` you tell Java: "look at the value and pick the type yourself".

```java
var count = 5;
var text = "hello";
var half = 0.5;
```

Here `count` is an `int`, `text` is a `String` and `half` is a `double`. The box still has a type, you just did not write it. A `var` needs a value on the same line, otherwise Java cannot know the type.

### Operators

An operator is a sign that does something with values. You know them from school: `+`, `-`, `*` and `/`. There is one more that is very useful, `%`, which gives the **remainder** of a division. And `+` also glues text together:

```java
String name = "Java";
System.out.println(17 % 5);
System.out.println("Hi " + name);
System.out.println(2 + 3 * 4);
```

This prints `2`, then `Hi Java`, then `14`. Multiplication goes before addition, as in school. `System.out.println` writes a value on the screen and moves to the next line.

## Why it exists

Think of a shop with shelves for different goods. If someone puts a bag of flour on the shelf for light bulbs, you want to hear about it at once, not when the customer opens the bag.

Types do this for programs. Before the program runs, the **compiler** reads your code. The compiler is the tool that checks it and turns it into something the computer can run. If you write `int age = "twelve";`, the compiler stops you, because text does not fit in a whole-number box. A mistake found early costs a minute. The same mistake found while the program runs for a customer costs much more.

Types also decide how big the box is. An `int` always takes the same small place in memory, so the computer handles it fast. The price is that the box has a fixed size, and that is the reason for the second trap below.

## The common mistakes

Here are three traps. The compiler says nothing about any of them, the program just gives a wrong answer.

### Trap 1: integer division

When both sides of `/` are whole numbers, the answer is a whole number too. The decimals are not rounded, they are thrown away.

```java
System.out.println(7 / 2);
System.out.println(7 / 2.0);
System.out.println((double) 7 / 2);
```

This prints `3`, then `3.5`, then `3.5`. If one side is a `double`, the whole calculation is done with decimals. When both are `int` variables, put `(double)` in front of one of them. That is called a **cast**: you ask Java to treat the value as another type.

### Trap 2: overflow

Think of the odometer of a car with five digits. After `99999` it goes back to `00000`. It does not break and it does not complain, it just starts again.

An `int` works like this. The biggest value it can hold is `2147483647`. One more, and it goes around to the smallest value:

```java
int big = 2147483647;
System.out.println(big + 1);
long bigger = big + 1L;
System.out.println(bigger);
```

This prints `-2147483648`, then `2147483648`. This is called **overflow**. For bigger numbers use `long`, a whole number with a much bigger box (about nine quintillion). The `L` after a number says "this one is a `long`". Be careful: `long bigger = big + 1;` is still wrong, because Java adds in `int` first and only then stores the result in the `long` box.

### Trap 3: == and equals on Strings

Picture two sheets of paper with the same words written on them. The question "is it the very same sheet?" has the answer no. The question "is the writing the same?" has the answer yes.

For objects such as `String`, these are two different questions. `==` asks "is it the very same object?". `equals` asks "are the letters the same, in the same order?".

```java
String a = new String("java");
String b = new String("java");
System.out.println(a == b);
System.out.println(a.equals(b));
```

The word `new` builds a brand new object, even when another one with the same letters already exists. So this prints `false`, then `true`. Sometimes `==` seems to work, because Java reuses identical text written in the code, and that hides the bug until the text comes from a file, from the user or from the command line. To compare the letters of two Strings, always use `equals`.

## In this lab

You will write three small programs, one for each trap: a division that keeps its decimals, a sum that does not overflow, and a comparison of two words. Between them there are short quizzes. Each program reads its numbers or words from the command line, and a starter file is waiting for you.
