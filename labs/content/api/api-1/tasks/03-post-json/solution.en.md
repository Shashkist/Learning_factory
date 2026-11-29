# Solution

```bash
curl -s -X POST -H 'Content-Type: application/json' -d '{"name": "tea-mug"}' http://127.0.0.1:5000/items | jq -r .id > ~/new-id.txt
```

The server answers `201 Created` and the new item, for example `{"id": 412, "name": "tea-mug", "code": "LAB-1a2b3c4d"}`. `jq -r .id` takes the id out of it, as bare text, and the file gets the number.

Why did the first try fail? If you wrote only `curl -X POST -d '{"name": "tea-mug"}' ...`, the server answered `415 Unsupported Media Type` and created nothing. When `curl` sends a body with `-d`, it labels the body as a web form, `application/x-www-form-urlencoded`. The API reads only JSON, and it will not guess: a body with another label is refused with `415`. The label travels in a header, and you set it yourself:

```
Content-Type: application/json
```

With `-H 'Content-Type: application/json'` the server knows that the body is JSON. This is the most common mistake with JSON APIs, and the status code tells it: `415` means "I do not accept this kind of body", so look at the `Content-Type` header before you look at the body.
