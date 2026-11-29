# Solution

```bash
cat > ~/team.py <<'EOS'
class Team:
    def __init__(self):
        self.members = []

    def add(self, member):
        self.members.append(member)
EOS
cd ~ && python3 -c "from team import Team; a = Team(); b = Team(); a.add('dana'); b.add('omer'); print(a.members, b.members)"
```

The trap is the natural first try:

```python
class Team:
    members = []

    def add(self, member):
        self.members.append(member)
```

With `members = []` in the class body, the list is created once, when Python runs the `class` statement. It belongs to the class, so every `Team` finds the same one list through `self.members`. The list is shared: `red.add("dana")` appends to that one list, and `blue.members` shows `['dana']` although nobody added anything to `blue`. A list can be changed in place, and `append` changes the shared list instead of giving the team a new one.

The fix is `self.members = []` inside `__init__`. `__init__` runs once for every new `Team`, so each team gets a brand new empty list, stored on that team (`self`). The same mistake appears as a default argument, `def __init__(self, members=[])`, because a default value is also created only once. Put in the class body what describes every object of the class (like a counter), and create in `__init__` what belongs to one object.
