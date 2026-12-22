# A first Java program

## What it is

A Java program is a text file that tells the computer what to do, one step after another, like a recipe. The text is called source code. Before it runs, a tool called the compiler reads it and turns it into something the computer understands. If the recipe has a mistake, the compiler says so before anything runs.

The smallest program is a class with a `main` method. A method is a named block of code that does one job. A class is a named box that holds code, and `main` is the door the computer enters first:

```java
public class Main {
    public static void main(String[] args) {
        System.out.println(4);
    }
}
```

`System.out.println` writes a value on the screen and moves to the next line.

## Why it exists

The computer cannot guess where to begin. `main` is the agreed starting point, so every Java program starts the same way and the tools know where to look.

## The common mistake

The file name and the class name must match. A class called `Main` lives in a file called `Main.java`, with the same capital letters. Another common slip is a missing `;` at the end of a line.
