# A rectangle that is a shape

Three files wait for you in `~/shapes`. `Shape.java` and `Main.java` are given and you do not change them. `Shape` is an abstract class: it keeps a name, can describe itself, and leaves `area()` for its subclasses to write. `Main.java` reads pairs of numbers after `java Main`, makes one `Rectangle` for each pair, prints the description of each one, and then the total area. `Rectangle.java` is a starter class with the gaps for you to fill.

```bash
java Main 3 4
```

prints two lines:

```
Rectangle with area 12, 3 by 4
Total area 12
```

The first part of the line, `Rectangle with area 12`, is written by `describe()` of `Shape`. The end of the line, `, 3 by 4`, comes from your `Rectangle`. The sizes can be any numbers, and any amount of pairs.

Right now the starter calls itself `Shape`, has an area of 0 and does not know its sizes. Do these things in `Rectangle.java`:

1. Add two **private** fields, one for the width and one for the height.
2. In the constructor, hand the right name to the parent with `super(...)`, and keep the width and the height in the fields.
3. Make `area()` return the width times the height.
4. **Override** `describe()`: return the text of the parent's `describe()` (use `super.describe()`), then `, `, the width, ` by ` and the height. Mind the comma, the spaces and the small letters.

To try it:

```bash
cd ~/shapes
javac *.java
java Main 3 4
```

Use `nano Rectangle.java` to edit the file. Remember to run `javac *.java` again after every change.
