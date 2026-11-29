# Solution

```bash
curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:5000/items/$(cat ~/missing-id.txt) > ~/missing-code.txt
```

`$(cat ~/missing-id.txt)` puts the id from the file into the address. `-o /dev/null` throws the body away, and `-w '%{http_code}'` makes `curl` print the status code after the request, so the file holds only the code, here `404`.

`404 Not Found` is the code of a thing that does not exist. The body says the same in words (`{"error": ...}`), but programs read the status code, not the words. Compare with `curl -i http://127.0.0.1:5000/items/1`: that item exists, so the answer is `200 OK`.

The first digit tells the family: `2xx` worked, `4xx` is a mistake of the client (you asked for something wrong), `5xx` is a mistake of the server.
