# Classes and objects

Until now you used types that Java gives you: `int`, `String`, arrays. Today you build a type of your own, such as a `Book` or a `Ticket`. This is the heart of Java, and everything in the next modules stands on it.

You compile and run as before. This lab keeps each program in a folder with several files: `Book.java` holds the class you write, and `Main.java` uses it. Compile them together with `javac *.java`, then run `java Main`.

## What it is

### A class and an object: a cookie cutter and cookies

A **class** is a cookie cutter: a description of the shape. It is not a cookie. An **object** is one cookie you cut with it. From one cutter you can make as many cookies as you like, and each one is separate: you can decorate one without changing the others. The keyword `new` cuts a cookie.

### Fields: the labelled boxes inside an object

Each cookie carries some information, say the colour and the size. In Java these are **fields**: variables that live inside the object, one set for every object.

```java
public class Book {
    String title;
    int pages;
}
```

This class says that every `Book` has a `title` and a `pages`. A field you do not set gets a **default value**: `0` for numbers, `false` for a `boolean` and `null` (which means "no object") for text and other objects.

### A constructor: filling in the form at the door

A **constructor** is a special block of code that runs once, at the moment `new` creates the object. It has the name of the class and no return type. Think of a form you fill in at the door of a club: you cannot enter without it.

```java
public Book(String title, int pages) {
    this.title = title;
    this.pages = pages;
}
```

Now `new Book("Dune", 412)` creates a book that already knows its title and its pages.

### this: "my own"

Look at the constructor again. The parameter is called `title`, and so is the field. When two boxes have the **same name**, the one that is closer wins: inside the constructor, `title` alone means the parameter, and the parameter **hides** the field (programmers say it *shadows* it). The word `this` means "this very object", so `this.title` is the field of the object being built, and `title` is the parameter. The line `this.title = title;` reads: copy the parameter into my own field.

### private and getters: a glass box with a front desk

If every field is open, any code anywhere can change it, even to a nonsense value like a book with minus 5 pages. The fix is **encapsulation**: keep the fields **private**, which means only the class itself can touch them, and let others ask through small methods. A method that only returns a field is called a **getter**.

```java
private String title;

public String getTitle() {
    return title;
}
```

Think of a bank: you never walk into the vault. You ask the clerk at the desk. The clerk can check your request first. Outside code now writes `book.getTitle()`, and `book.title` no longer compiles.

### static: one for the whole class

A normal field belongs to each object. A **`static`** field belongs to the class itself: there is exactly one of it, shared by all objects. Picture one scoreboard in a hall with many players. Each player has their own name tag (a normal field), but there is a single scoreboard (a static field).

```java
public class Ticket {
    private static int next = 1;
    private int number;

    public Ticket() {
        this.number = next;
        next++;
    }
}
```

The first ticket takes number 1 and raises the shared counter to 2. The second takes 2, and so on. The number stays in the ticket's own field, and the counter is shared.

### toString: how an object introduces itself

If you print an object you wrote, Java prints a code like `Book@1b6d3586`: the class name and a number. To control the text, write a method named `toString` that returns a `String`. `System.out.println(book)` calls it for you.

```java
@Override
public String toString() {
    return title + " (" + pages + " pages)";
}
```

The line `@Override` tells the compiler "I mean to replace the method that every object already has". If you misspell the name, the compiler tells you.

## Why it exists

Real programs deal with things: books, tickets, students, orders. A class lets you keep the data of one thing and the actions on it in one place, with a name that says what it is. Without classes you would carry loose variables like `title1`, `pages1`, `title2`, `pages2`, and you would copy the same code again and again.

The constructor makes sure no object starts half empty. Private fields and getters let a class protect its own rules, so a bug cannot hide in a hundred places. `static` is for what really belongs to everyone, like a counter. `toString` makes an object easy to see when you debug.

## The common mistakes

### Mistake 1: a constructor that forgets this

The compiler accepts this code, and it even runs:

```java
public Book(String title, int pages) {
    title = title;
    pages = pages;
}
```

Both sides of `title = title;` are the parameter, so the parameter is copied into itself and the field is never touched. The book is left with its default values: `null` for the title and `0` for the pages. The program prints `null (0 pages)`, no error, and you stare at it. When a value comes out `null` or `0` and you are sure you set it, check for the missing `this.`.

### Mistake 2: static where each object needs its own

If `title` is `static`, there is one title for all books, and the last `new Book(...)` overwrites it for everybody. Ask yourself: does each object need its own value, or does everyone share one? A name or a number of pages is the object's own. A counter of how many objects exist is shared.

### Mistake 3: a copy of the counter that is not shared

A counter without `static` is a field of each ticket, so each ticket starts with its own fresh counter, and every ticket is number 1. Also, do not print the shared counter in `toString`: it shows the latest number for every ticket. Copy the counter into the ticket's own field when the ticket is made.

## In this lab

You will write two classes. A `Book` that knows its title and its pages and describes itself, and a `Ticket` that gets the next number from a shared counter. A given `Main.java` uses each class, so you edit only the class file. Between them there are short quizzes about `this`, `static` and `private`.
