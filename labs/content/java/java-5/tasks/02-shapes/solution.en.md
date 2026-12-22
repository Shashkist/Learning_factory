# Solution

```java
public class Rectangle extends Shape {
    private final int width;
    private final int height;

    public Rectangle(int width, int height) {
        super("Rectangle");
        this.width = width;
        this.height = height;
    }
    // ... the methods are in the next block
}
```

```java
// inside the same class Rectangle:
    @Override
    public int area() {
        return width * height;
    }

    @Override
    public String describe() {
        return super.describe() + ", " + width + " by " + height;
    }
}
```

## Why it works

`extends Shape` says that a `Rectangle` is a kind of `Shape`: it inherits `getName()` and `describe()`, and it promises to write the abstract `area()`. Without that method the class would not compile.

The parent keeps its name in a private field, so the `Rectangle` cannot touch it. That is why the constructor calls `super("Rectangle")` as its very first line: it hands the name up, and the parent stores it. Then the constructor keeps the new things, the width and the height, in the fields of the rectangle itself, with `this.` in front because the parameters have the same names.

`area()` replaces the empty promise with the real rule, the width times the height. `describe()` is an override: the same name and the same parameters as the one in `Shape`, so for a `Rectangle` Java runs this version. Inside it, `super.describe()` runs the parent's version, which builds `Rectangle with area 12` and calls `area()` on this very rectangle. We only add `, 3 by 4` at the end, so we do not write the same text twice.

Because `Main` keeps every rectangle in a `Shape` array, this is polymorphism: the variable says `Shape`, but Java looks at the real object and runs the `Rectangle` versions of `area()` and `describe()`. The fields are `private`, so only the class decides its own sizes, and they are not `static`, so every rectangle has its own.
