# Solution

```bash
python3 -c '
count = 0
with open("log.txt") as f:
    for line in f:
        if "WARN" in line:
            count += 1
print(count)
' > ~/warn-count.txt
cat ~/warn-count.txt
```

`for line in f:` reads the file one line at a time, and `"WARN" in line` is `True` for a line that contains the text, so `count` goes up by one for each such line. A line with `WARN` twice is still one line, and `WARNING` contains `WARN`, so it counts too. The test is case sensitive: `warn` in lower case is a different text and does not count.

A shorter way is `sum("WARN" in line for line in f)`, because `True` counts as 1. Do not use `f.read().count("WARN")`: that counts every occurrence, so a line with `WARN` twice would be counted twice.
