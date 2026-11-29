# Merge two dicts

Write a Python script `~/merge.py` that merges two dicts, where the second one wins.

1. `python3 merge.py` gets two dicts, `A` and `B`, written `k=v,k=v` (keys and values are plain text).
2. It prints the merged dict in the same form, `k=v,k=v`. When a key is in both, the value from `B` is used.
3. The keys come in the order that a dict merge gives: the keys of `A` first, then the new keys of `B`. Do not sort them.

Try it: `python3 merge.py a=1,b=2 b=3,c=4` should print `a=1,b=3,c=4`.

Hint: turn each argument into a dict first (split at the commas, then split every pair at the first `=`). Then `{**a, **b}` builds a merged dict where the later one wins.
