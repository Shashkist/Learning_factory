# Methods, arrays and program arguments

So far all your code lived in `main`. That works for ten lines, but not for a hundred. Today you learn three tools that keep a program tidy and let it deal with many values: **methods** (named pieces of work), **arrays** (a row of values) and **`args`** (the words typed after `java Main`).

You already know how to compile and run a program: `javac Main.java`, then `java Main 7 2`. You can try the short snippets below in `jshell`, as before.

## What it is

### A method: a recipe card

Picture a recipe card called "make a sandwich". You hand over the ingredients, follow the card, and get a sandwich back. A **method** is that card: a block of code with a name, which you can run whenever you want by writing its name. Running it is called a **call**.

The ingredients are the **parameters**, and the dish you get back is the **return value**.

```java
public class Main {
    static int add(int a, int b) {
        return a + b;
    }

    public static void main(String[] args) {
        int sum = add(2, 3);
        System.out.println(sum);
    }
}
```

This prints `5`. Read the first line of `add` from left to right. The `int` before the name is the type of the value that comes back. Then comes the name `add`, then the list of parameters in parentheses: two `int` boxes called `a` and `b`. The word `return` hands the value back and ends the method at once. For now, write `static` in front of every method that `main` calls (it gets its full explanation in the next module).

In the call `add(2, 3)`, the values `2` and `3` are called **arguments**. Java copies them into the parameters `a` and `b`, so inside the method `a` is 2 and `b` is 3. The whole call `add(2, 3)` then becomes the value 5, and you can use it anywhere a number fits: `add(2, 3) * 2` is 10.

Some methods do a job and give nothing back, like a note you pin on a board. Their return type is the word `void`:

```java
static void greet(String name) {
    System.out.println("Hello " + name);
}
```

`greet("Dana")` prints `Hello Dana`, and there is no value to store. Notice the difference: `println` shows something on the screen, while `return` gives a value back to the code that called the method. The screen is for people, the return value is for the program.

### Overloading: one name, different ingredients

The word "cut" means something a bit different for bread and for a cake, and you pick the right knife by looking at what is on the table. Java does the same. You may write several methods with the **same name** as long as their parameter lists differ (in the number of parameters or in their types). This is called **overloading**, and Java picks the right method by looking at the arguments of each call.

```java
public class Main {
    static int twice(int x) { return x * 2; }
    static String twice(String s) { return s + s; }

    public static void main(String[] args) {
        System.out.println(twice(4));
        System.out.println(twice("ab"));
    }
}
```

This prints `8` and then `abab`. Two methods that differ only in their return type are not allowed, because Java could not tell them apart at the call.

### An array: a row of numbered lockers

Imagine a row of lockers in a school corridor. All of them are the same size and they hold the same kind of thing, and each has a number painted on it. The numbering starts at **0**, not at 1. An **array** is that row. The number of a locker is called its **index**, and the number of lockers is the array's `length`. The size is fixed when the array is created.

```java
int[] scores = {7, 9, 4};
System.out.println(scores[0]);
System.out.println(scores.length);
scores[1] = 10;
```

The type `int[]` means "an array of `int`". The first line makes an array of three numbers. The next two lines print `7` (the first item has index 0) and `3`. The last line replaces the second item, `9`, with `10`. Note that `length` has no parentheses here. You can also make an array with `new int[3]`: three lockers, and Java puts 0 in each of them until you store something else.

A `for` loop is the natural way to walk along an array, with the index as the counter:

```java
int[] scores = {7, 9, 4};
int total = 0;
for (int i = 0; i < scores.length; i++) {
    total = total + scores[i];
}
System.out.println(total);
```

This prints `20`. The condition is `i < scores.length`: the last index is one less than the length.

### args and Integer.parseInt: the words after java Main

Every `main` has a parameter that you have been typing since the first lab: `String[] args`. It is an array of `String`s, and Java fills it with the words you type after the program name. For `java Main 4 5`, the array `args` holds two words, `args[0]` is `"4"`, and `args.length` is 2.

But these are words, not numbers: `"4"` is text. Adding two pieces of text glues them side by side, and `"4" + "5"` gives `"45"`. To get a real number, use `Integer.parseInt`, which reads a piece of text and gives back the `int` it spells:

```java
public class Main {
    public static void main(String[] args) {
        int a = Integer.parseInt(args[0]);
        int b = Integer.parseInt(args[1]);
        System.out.println(a + b);
    }
}
```

Run `java Main 4 5` and it prints `9`. A negative number such as `-5` and a number with many digits such as `120` work too.

## Why it exists

**Methods** give a name to a piece of work. You write it once and call it from ten places, and when it has a bug you fix it in one place. They also let `main` read like a short story: "read the numbers, find the largest, print it".

**Arrays** exist because programs often hold many values of one kind. A shop has hundreds of prices, and you cannot declare a hundred variables, each with its own name. With an array you keep them in one place and walk along them with a loop.

**`args`** lets a program get its input at the moment you start it, without stopping to ask. This is how everyday tools work: in `ls -l`, the `-l` is an argument.

## The common mistakes

The compiler accepts all three of these. The program starts, and then it crashes, answers wrongly, or (mistake 3) quietly drops a result.

### Mistake 1: an index past the end

An array of 3 items has the indexes 0, 1 and 2. There is no index 3:

```java
int[] scores = {7, 9, 4};
System.out.println(scores[3]);
```

Java stops the program with `ArrayIndexOutOfBoundsException: Index 3 out of bounds for length 3`. It is the off-by-one from the last lab again: a loop with `i <= scores.length` does the same on its last round. The same happens with `args[0]` when you typed no words at all, because then `args` is empty. Loop with `<` and `length`, and check `args.length` before you read from `args`.

### Mistake 2: text that is not a number

`Integer.parseInt("abc")` cannot turn the word into a number, so the program stops with `NumberFormatException`. The same happens for `"1.5"` and for an empty piece of text. The argument is not a whole number, and `parseInt` only accepts whole numbers.

### Mistake 3: a result that is thrown away

```java
add(2, 3);
```

This line calls the method and then forgets the answer, so inside a `Main.java` file nothing visible happens. (In `jshell` you would see `$1 ==> 5`, because jshell shows every value for you.) If you want to see the value, store it in a variable or print it: `System.out.println(add(2, 3));`. A method that should give back a value must also reach a `return` on every path, or the compiler complains.

## In this lab

You will write two programs: one that adds up all the numbers given on the command line, and one that finds the largest of them with an array and a method of your own. Between them there are short quizzes about return values, overloading and arrays. A starter file is waiting for each program.
