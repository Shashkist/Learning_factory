# Add an item

Add a new item to the API.

1. Send a `POST` request to `http://127.0.0.1:5000/items` with a JSON body that gives the name of the item: `{"name": "tea-mug"}`.
2. The server creates the item and gives it an id. Find that id in the reply.
3. Save the id, only the number, in the file `~/new-id.txt`.

Hint: `curl` sends a `GET` unless you say otherwise. `-X POST` changes the method and `-d '...'` sends a body. Read the answer of the server with care: it tells you what happened.
