# Solution

```bash
cat > ~/counter.py <<'EOS'
class Visitor:
    count = 0

    def __init__(self, name):
        self.name = name
        Visitor.count += 1
EOS
cd ~ && python3 -c "from counter import Visitor; print(Visitor.count); a = Visitor('Dana'); b = Visitor('Omer'); print(Visitor.count, a.count, b.count)"
```

`count = 0` sits in the class body, so there is one `count`, stored in the class, and every instance reads it from there. `Visitor.count += 1` changes that one shared number. Compare it with `self.count += 1`: that line reads the class number, adds one, and stores the result in the instance, so each visitor gets its own private `count` and `Visitor.count` stays at `0`. A value that describes every object of the class belongs in the class, and a value that describes one object belongs in `self`.
