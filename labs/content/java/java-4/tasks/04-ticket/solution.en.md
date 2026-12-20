# Solution

```java
public class Ticket {
    private static int next = 1;
    private final int number;
    private final String owner;

    public Ticket(String owner) {
        this.owner = owner;
        this.number = next;
        next++;
    }

    @Override
    public String toString() {
        return "Ticket #" + number + " for " + owner;
    }
}
```

## Why it works

There are two kinds of box. `number` and `owner` are normal fields: every ticket has its own pair, like the number printed on a paper ticket. `next` is `static`, so there is only one of it for the whole class, like the roll of numbers in the machine. It starts at 1, and every ticket sees the same box.

The constructor does three small steps in order. `this.owner = owner;` copies the parameter into the field (the parameter has the same name, so `this.` tells them apart). `this.number = next;` copies the current value of the shared counter into the ticket's own number, so the ticket keeps it for good. Then `next++;` moves the shared counter on, ready for the next ticket. So the first ticket takes 1, the second 2, the third 3, and the fourth or the tenth ticket just keeps counting.

If `next` were not `static`, each ticket would get its own fresh counter that starts at 1, and every ticket would be number 1. If `toString` printed `next` itself and not the ticket's own `number`, every ticket would show the latest number, because they all read the same box. And if the fields were `public`, any code could change a number after the ticket was made. Keeping them `private` means only the class decides the numbers. The `toString` returns `Ticket #`, the number, ` for ` and the owner, with the exact capital letter and spaces, and `println(tickets[i])` calls it.
