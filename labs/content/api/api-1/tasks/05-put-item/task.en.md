# Rename an item

The API has an item named `old-mug`. Its id is in the file `~/item-id.txt`.

Rename that item to `renamed-mug`. Use a `PUT` request, which changes an item that exists, to `http://127.0.0.1:5000/items/<id>` with the id from the file and a JSON body with the new name.

After your request the same item, with the same id, must have the new name, and there must be no other item with that name. A `POST` would create a second item and leave the old one as it was.

Hint: read the id with `cat ~/item-id.txt`, or put it into the address with `$(cat ~/item-id.txt)`. The reply shows the updated item, so you can see that it worked.
