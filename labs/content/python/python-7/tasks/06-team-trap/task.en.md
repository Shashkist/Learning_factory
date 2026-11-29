# Two teams

Write a Python file `~/team.py` with a class `Team` for a project.

1. `Team()` makes an empty team.
2. `team.add(member)` adds a name to the team. The names are kept in `team.members`, a list, in the order they were added. A name that is added twice appears twice.
3. Every team keeps its own members: adding a name to one team never changes another team.

Try it:

```python
red = Team()
blue = Team()
red.add("dana")
blue.add("omer")
print(red.members, blue.members)
```

This should print `['dana'] ['omer']`. Make a few more teams, add a few names, and read `members` of each one before you say it is done.
