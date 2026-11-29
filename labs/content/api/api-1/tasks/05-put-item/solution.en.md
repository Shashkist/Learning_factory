# Solution

```bash
curl -s -X PUT -H 'Content-Type: application/json' -d '{"name": "renamed-mug"}' http://127.0.0.1:5000/items/$(cat ~/item-id.txt)
```

The server answers `200 OK` and the updated item, with the same id and the name `renamed-mug`. The address of a single item, `/items/<id>`, names the thing you change; the body says what to change it to.

`PUT` and `POST` are different on purpose. `POST` to `/items` means "add one more", and the server picks a new id and answers `201 Created`. `PUT` to `/items/<id>` means "change this one", and the id stays. For a missing id a `PUT` answers `404`.

The JSON header is needed here, exactly as when you created an item: without `-H 'Content-Type: application/json'` the server answers `415` and changes nothing.
