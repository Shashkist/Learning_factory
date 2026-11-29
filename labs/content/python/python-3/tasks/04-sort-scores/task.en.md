# Sort the scores

Write a Python script `~/scores.py` that sorts `(name, score)` pairs by the score, highest first.

1. `python3 scores.py` gets pairs written `name:score` as arguments. A score is a whole number and may be negative. The scores in one run are all different.
2. It prints one line per pair, `name score` (a space between them), the highest score first.

Try it: `python3 scores.py dana:70 omer:95 noa:80` should print `omer 95`, then `noa 80`, then `dana 70`.

Hint: split each argument at the colon, and keep the pair as a tuple `(name, score)`. A score must be a number to sort correctly. A list of tuples sorts with `pairs.sort(key=..., reverse=True)`, where `key` says what to sort by.
