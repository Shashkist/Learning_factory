# Solution

```java
public class Coffee implements Priced {
    private final int shots;

    public Coffee(int shots) {
        this.shots = shots;
    }

    @Override
    public int priceInCents() {
        return 300 + 50 * shots;
    }

    @Override
    public String label() {
        return "Coffee with " + shots + " shots, " + Priced.super.label();
    }
}
```

## Why it works

`implements Priced` is a promise: this class has everything the interface asks for. The only method of `Priced` without a body is `priceInCents()`, so `Coffee` must write it, and it does: 300 plus 50 for each of its own shots. The shots live in a `private` field, one for each coffee, so a coffee with 2 shots costs 400 and a coffee with 5 shots costs 550.

`label()` already has a body in the interface, a default one. A class may use it as it is, or override it. Here we override it: the same name and the same parameters, with `@Override` above, so Java runs our version for a `Coffee`. Inside it, `Priced.super.label()` runs the interface's own version for this very coffee. That version calls `priceInCents()`, which is the price of this coffee, and builds `Price: 400 cents`. We only put `Coffee with 2 shots, ` in front of it, so the price text is written once, in the interface.

`Main` holds the coffees in an array of `Priced`, which is polymorphism again: the variable says `Priced`, and Java runs the `Coffee` versions. The last line comes from the static method `Priced.free()`. A static interface method belongs to the interface, so you call it with the name of the interface and no object, and it gives an item that costs 0.
