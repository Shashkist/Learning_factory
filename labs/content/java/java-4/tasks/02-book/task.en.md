# A book that knows itself

Two files wait for you in `~/book`. `Main.java` is given and you do not change it: it makes a book from the two words typed after `java Main`, and prints the book, its title and its pages. `Book.java` is a starter class with the gaps for you to fill.

```bash
java Main Dune 412
```

prints three lines:

```
Dune (412 pages)
Dune
412
```

The first line is the book itself, as `println(book)` shows it. Then comes `getTitle()` and then `getPages()`.

Right now the starter keeps nothing and the book prints as a code like `Book@1b6d3586`. Do four things in `Book.java`:

1. Add two **private** fields, one for the title and one for the pages.
2. In the constructor, keep the title and the pages in the fields. The parameters are named like the fields, so use `this.`.
3. Make `getTitle()` and `getPages()` return the fields.
4. Add a `toString()` that returns the title, a space, and the pages in brackets with the word `pages`, for example `Dune (412 pages)`. It must work for any book.

To try it:

```bash
cd ~/book
javac *.java
java Main Dune 412
```

Use `nano Book.java` to edit the file. Remember to run `javac *.java` again after every change.
