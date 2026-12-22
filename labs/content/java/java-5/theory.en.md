# Inheritance, interfaces and polymorphism

In the last lab you built your own classes: fields, a constructor, `this`, `private` and `toString`. Today classes start to work together. One class can build on another instead of copying it, and a program can treat different objects in the same way. You compile and run as before, with `javac *.java` and `java Main`, and in both tasks the given files stay as they are: you write only one class.

## What it is

### extends: a subclass inherits

Think of a family recipe book. A new cook does not write every recipe from the start: they take the family's book and add their own pages. In Java a class can do the same with the keyword `extends`. The class you start from is the **parent** (also called the superclass), and the new class is the **subclass**. The subclass **inherits** the fields and methods of its parent: it has them without writing them again, and then it adds its own.

```java
public class Animal {
    public String sound() {
        return "...";
    }
}

public class Dog extends Animal {
}
```

`new Dog().sound()` works, although `Dog` is empty. A `Dog` is a kind of `Animal`. A `private` member of the parent stays private: the subclass has it, but cannot name it, and it asks the parent through a public method, as in the last lab.

### abstract: a class with a gap

Sometimes the parent knows a part of the work and cannot know the rest. A `Shape` knows its name, but how to measure an area depends on the shape. An **abstract class** is marked with `abstract`, may have a method with no body, also marked `abstract`, and you can never make an object of it with `new`. Each subclass must fill the gap, or it does not compile.

```java
public abstract class Shape {
    private final String name;

    protected Shape(String name) {
        this.name = name;
    }

    public abstract int area();
}
```

The word `protected` means: this class and its subclasses may use it, and nobody else.

### super: talking to the parent

A subclass often needs the parent. In a constructor, `super(...)` calls the constructor of the parent. It has to be the **first line** of the constructor. Inside a method, `super.describe()` runs the parent's version of the method, so that you add to the work and not write it again.

```java
public class Rectangle extends Shape {
    private final int width;
    private final int height;

    public Rectangle(int width, int height) {
        super("Rectangle");
        this.width = width;
        this.height = height;
    }
}
```

The parent's private name can only be filled by the parent's own constructor. So the subclass hands the name up with `super("Rectangle")`.

### Overriding and polymorphism

When a subclass writes a method with **exactly the same name and the same parameters** as one of the parent, it **overrides** it: for objects of the subclass, the new version runs. Put `@Override` above it, as you did with `toString`, and the compiler checks that you really replace something.

```java
@Override
public String describe() {
    return super.describe() + ", " + width + " by " + height;
}
```

Now the great idea of the lesson. A variable of the parent type may hold an object of a subclass: `Shape s = new Rectangle(3, 4);`. When you call `s.describe()`, Java looks at the real object when the program runs, and runs the version of the `Rectangle`. This is **polymorphism**, "many forms": one call, and every object does it in its own way. So you can keep rectangles, circles and triangles in one `Shape` array and call `area()` on each, without asking what each one is.

### interface: a promise, and implements

A class can have only one parent, but it can keep many promises. An **interface** is a list of methods a class promises to have. A class says `implements` and writes them.

```java
public interface Priced {
    int priceInCents();

    default String label() {
        return "Price: " + priceInCents() + " cents";
    }

    static Priced free() {
        return () -> 0;
    }
}
```

Here `() -> 0` is a short way to make a small `Priced` whose price is 0; you will meet the arrow again in lab 9.

A method with no body is the promise. A **`default`** method has a body, so every class gets it for free and may override it. A **`static`** method belongs to the interface itself: you call it as `Priced.free()`, with no object. A class that says `class Coffee implements Priced` must write `priceInCents()`, and it may keep the default `label()` or replace it. To use the interface's version from inside the replacement, write `Priced.super.label()`.

## Why it exists

Without inheritance you copy the same fields and methods into every class, and when one changes you must change them all. A parent keeps the shared part in one place. Polymorphism lets code that works with a `Shape` or with a `Priced` stay the same when you add a new kind later: nobody has to change `Main`. An interface lets very different classes, a coffee and a ticket, be used in the same way, because both promise a price.

## The common mistakes

### Mistake 1: a constructor that forgets super

If the parent has a constructor that needs a parameter, and the subclass constructor does not start with `super(...)`, Java quietly tries to call the parent's constructor with no arguments. There is none, and the code does not compile. The fix: the first line of the subclass constructor is `super(...)` with the right values. Also take care of what you hand up: `super("Shape")` compiles, and every rectangle then calls itself `Shape`.

### Mistake 2: an overload that is taken for an override

If you write `describe(int digits)` in the subclass, you did not replace `describe()`. This is an **overload**: a new method with the same name and other parameters, and it stands beside the old one. For a `Rectangle`, `describe()` still runs the parent's version, with no error. A wrong name, such as `Describe()` or `label` written with a capital letter, does the same. Always write `@Override`: with it the compiler stops you at once.

### Mistake 3: the default method on the wrong object

When you override a default method and want the interface's text, write `Priced.super.label()`. If you call the method on another object, such as `Priced.free().label()`, you get that object's text, and the price shown is not the price of your coffee. The word `super`, after the name of the interface, means: the version of the interface, for this very object.

## In this lab

You will write two classes. A `Rectangle` that extends the abstract `Shape`, hands its name up with `super(...)` and overrides `area()` and `describe()`, and a `Coffee` that implements `Priced`, and overrides its default `label()`. A given `Main.java` uses each class, so you edit only the class file. Between them there are short quizzes about `extends`, overriding and default methods.
