# Solution

```bash
cat > ~/review/median.py <<'EOF'
def median(values):
    """Return the median of a non-empty list of numbers."""
    if not values:
        raise ValueError("median of an empty list")
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2
EOF
python3 -c 'from median import median; a = [4, 1, 3, 2]; print(median(a), a)'
```

The given code had two bugs, and the code looked neat. It sorted the list it was given with `values.sort()`, which reorders the caller's list: the answer is right, and the list changed behind the caller's back. `sorted(values)` makes a new list instead. And for a list with two middle values it returned one of them, `values[mid]`, instead of the mean of the two: `median([4, 1, 3, 2])` has to be 2.5, not 3.

When an assistant writes code, you still own it: run it on cases with an odd and an even count, check that the input is untouched, and test the edge case of an empty list.
