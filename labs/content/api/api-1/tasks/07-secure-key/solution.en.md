# Solution

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:5000/secure > ~/secure-codes.txt
curl -s -o /dev/null -w '%{http_code}\n' -H 'X-API-Key: lab-key-123' http://127.0.0.1:5000/secure >> ~/secure-codes.txt
curl -s -H 'X-API-Key: lab-key-123' http://127.0.0.1:5000/secure > ~/secure.json
```

Without the header the server answers `401 Unauthorized`: "I do not know who you are". With `X-API-Key: lab-key-123` it answers `200 OK` and a body with a `token`. The key is sent in a header and not in the address, so it does not stay in logs and in the history of links.

The file `~/secure-codes.txt` holds `401` and then `200`. The first command uses `>` and starts the file, the second uses `>>` and adds a line. The third command saves the body of the call that worked.

The token is new each time the API starts, so a body that you saved earlier is useless after a restart. A wrong key, such as `lab-key-124`, gets `401` too. Keep real keys secret: this one is a fake value for the lab, and a real key never goes into a file that others can read.
