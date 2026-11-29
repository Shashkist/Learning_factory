# The answer for a missing item

The API gives one item at `http://127.0.0.1:5000/items/<id>`, where `<id>` is the number of the item. The file `~/missing-id.txt` holds an id that no item has.

Ask the API for that item and write the **status code** of the reply (a number of three digits, not the body) into the file `~/missing-code.txt`.

1. Read the id: `cat ~/missing-id.txt`.
2. Ask for `http://127.0.0.1:5000/items/<id>` with that id.
3. Write only the status code of the reply into `~/missing-code.txt`.

Hint: `curl -s -o /dev/null -w '%{http_code}' URL` throws the body away and prints only the status code. `curl -i` prints the status line first.
