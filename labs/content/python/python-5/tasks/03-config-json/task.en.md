# Turn off debug

The file `~/config.json` holds the settings of a small tool. One of them is `"debug": true`.

Change it so that `debug` is `false`, and save the result in the same file, `~/config.json`.

1. Use Python to do it: read the file with the `json` module, change the value, and write it back. Do not edit the text by hand.
2. Every other key and value stays exactly as it was. There is another `true` in the file, and it must stay `true`.
3. The file stays valid JSON and stays easy to read: spread over several lines with indentation, not squeezed into one line.

Hint: `json.load(f)` gives a dict, and in Python the value is written `False`, with a capital F. `json.dump(data, f, indent=2)` writes the file back with indentation. If something goes wrong and the file is lost, use Restart task to get the original again.

Careful: `open("config.json", "w")` empties the file at once, so read the file first and open it for writing only after that.
