# Solution

```bash
jq . ~/app/settings.json
sed -i 's/"workers": 4$/"workers": 4,/' ~/app/settings.json
jq . ~/app/settings.json
```

The first `jq` prints a parse error such as `Expected separator between values at line 4, column 3`. The parser reached line 4 (`"log_level"`) and found a new key where it expected a comma. So the mistake is on the line before: `"workers": 4` is missing the comma at its end. In JSON every pair except the last needs a comma after it.

The `sed` command adds the comma. You can also open the file with `nano ~/app/settings.json` and type it. The second `jq .` prints the whole file nicely: that means it is valid now.

Fix only the syntax. The four settings must keep their values: `orders`, `4`, `info` and `false`.
