# One field with jq

The reply of `GET http://127.0.0.1:5000/items` is a JSON object with a list `items`, and every item has an `id`, a `name` and a `code`. `jq` is a tool that reads JSON and prints the part that you ask for.

Take the `code` of the first item of the list and write it into the file `~/first-code.txt`: only the code, as plain text, with no quotes around it and nothing else.

1. Get the reply of `/items` with `curl -s`.
2. Pipe it into `jq` with a filter that goes to the first element of `items` and then to its `code`.
3. Send the output of `jq` into `~/first-code.txt`.

Hint: `jq '.items'` gives the list, `jq '.items[0]'` gives its first element. Without an option `jq` prints a string with its JSON quotes; see `jq --help` for the option that prints the raw text.
