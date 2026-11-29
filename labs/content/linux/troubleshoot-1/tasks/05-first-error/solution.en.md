# Solution

```bash
awk '$3 == "ERROR" {print $4; exit}' ~/logs/orders.log > ~/cause.txt
cat ~/cause.txt
```

`awk` splits every line into columns. The condition `$3 == "ERROR"` is true only when the third column, the level, is exactly `ERROR`. The action prints the fourth column, the code, and `exit` stops at the first match. The redirect writes it to `~/cause.txt`. The answer is the code `E1042`.

Two traps in this log. A plain `grep -m1 ERROR` stops earlier, at a `WARN` line whose text ends with the word ERROR: the word is in the text, but the level of that line is `WARN`. And the code `E2003` is a later `ERROR`, not the first. The file `orders-staging.log` is a decoy from the staging environment, with its own first `ERROR`: always make sure that you read the file you were asked about.

Typing the answer by hand, `echo E1042 > ~/cause.txt`, works as well, once you have found it in the right place.
