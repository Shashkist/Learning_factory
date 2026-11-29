# Solution

```bash
curl -s -o /dev/null -w '%{http_code}' -X DELETE http://127.0.0.1:5000/items/$(cat ~/delete-id.txt) > ~/delete-code.txt
```

The server answers `204 No Content`: the delete worked and there is nothing to send back, so the body is empty. That is why you read the status code: `-o /dev/null` drops the (empty) body and `-w '%{http_code}'` prints the code, so the file holds `204`.

Try the same `DELETE` again and the server answers `404 Not Found`, because the item no longer exists. This is why the code has to be saved in the same command that deletes. You can check the result with `curl -s http://127.0.0.1:5000/items`: the item is gone and items 1, 2 and 3 are still there.

Compare the codes you know now: `200 OK` for a read or an update, `201 Created` for a new item, `204 No Content` for success with no body, `404 Not Found` for a missing item.
