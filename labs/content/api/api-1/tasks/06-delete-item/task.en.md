# Delete an item

The API has an item named `scrap`. Its id is in the file `~/delete-id.txt`.

1. Delete that item with a `DELETE` request to `http://127.0.0.1:5000/items/<id>`, with the id from the file.
2. A successful delete has no body, so the status code is the answer. Write the status code that the server answered into the file `~/delete-code.txt`.

Delete only that item: the three original items, ids 1, 2 and 3, must stay.

Hint: do both in one command. A second `DELETE` of the same id would answer a different code, because the item is already gone. `curl -s -o /dev/null -w '%{http_code}'` prints the status code only.
