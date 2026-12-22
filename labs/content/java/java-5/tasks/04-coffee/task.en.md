# A coffee with a price

Three files wait for you in `~/coffee`. `Priced.java` and `Main.java` are given and you do not change them. `Priced` is an interface: it asks every class that implements it for `priceInCents()`, it has a **default** method `label()` that already writes `Price: <price> cents`, and a **static** method `free()` that gives an item that costs 0. `Main.java` makes one `Coffee` for each number typed after `java Main` (the number of shots), prints the label of each coffee, then the total, and then the label of `Priced.free()`. `Coffee.java` is a starter class with the gaps for you to fill.

```bash
java Main 2
```

prints three lines:

```
Coffee with 2 shots, Price: 400 cents
Total 400 cents
Price: 0 cents
```

The end of the first line, `Price: 400 cents`, is the text the interface already writes. The start, `Coffee with 2 shots, `, comes from your `Coffee`. A coffee costs 300 cents plus 50 cents for each shot. The shots can be any number, and any amount of coffees.

Right now the starter keeps nothing and costs 0. Do these things in `Coffee.java`:

1. Add a **private** field for the shots.
2. In the constructor, keep the shots in the field (use `this.`).
3. Make `priceInCents()` return 300 plus 50 for each shot.
4. **Override** `label()`: return `Coffee with `, the shots, ` shots, ` and then the text of the interface's own `label()`. Inside the class you reach it with `Priced.super.label()`, so you do not write the price text again.

To try it:

```bash
cd ~/coffee
javac *.java
java Main 2
```

Use `nano Coffee.java` to edit the file. Remember to run `javac *.java` again after every change.
