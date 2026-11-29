# Solution

```bash
curl -s http://127.0.0.1:5000/items | jq -r '.items[0].code' > ~/first-code.txt
```

The filter `.items[0].code` reads: go into the field `items`, take element `0` (the first one, counting starts at zero), and take its field `code`. The result is a JSON string, so plain `jq` prints it with quotes, `"LAB-1a2b3c4d"`. The option `-r` is "raw output": it prints the text without the quotes, `LAB-1a2b3c4d`, which is what the file needs.

`jq` is the usual tool to use with `curl` for the replies of an API: `curl -s URL | jq .` shows a tidy layout, and `jq -r '.items[].name'` lists the name of every item, one per line.

The code changes each time the API starts. The check compares the file with the code that the API gives now, so use the current reply.
