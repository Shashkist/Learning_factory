# An API key

The route `/secure` of the API, `http://127.0.0.1:5000/secure`, answers only a caller that proves who it is with an API key, sent in a header: `X-API-Key: lab-key-123`. The key here is a fake lab value.

1. Call `/secure` first **without** the header, and then **with** it. Look at the status code of each answer.
2. Write the two status codes into the file `~/secure-codes.txt`, one per line, in that order.
3. Save the body of the call that worked into the file `~/secure.json`. It holds a `token`.

Hint: `-H 'Header: value'` adds a header to the request. `curl -s -o /dev/null -w '%{http_code}\n' URL` prints only the status code and a newline. Use `>` for the first line of the file and `>>` to add the second.
