# Solution

```bash
python3 -c '
import json

with open("config.json") as f:
    data = json.load(f)
data["debug"] = False
with open("config.json", "w") as f:
    json.dump(data, f, indent=2)
'
cat ~/config.json
```

`json.load(f)` turns the JSON text into Python objects: an object becomes a dict, a list becomes a list, `true` becomes `True`. `data["debug"] = False` changes one key and leaves the rest as it was, which is why this is better than a text replace of `true` by `false`: a replace would change the other `true` as well. `json.dump(data, f, indent=2)` turns the Python objects back into JSON text, and `indent=2` spreads it over many lines.

Read first, write after. The first `with` closes the file when it ends, and only then the file is opened with `"w"`, which empties it. Doing both in one step, `open("config.json", "w")` before `json.load`, leaves you with an empty file and nothing to read.
