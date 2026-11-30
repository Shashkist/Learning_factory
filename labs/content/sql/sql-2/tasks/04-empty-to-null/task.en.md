# Turn empty strings into NULL

In the table `answers` (`id`, `name`, `color`, `comment`), a survey left some answers empty. Some of them are an empty string `''`, which is a value that looks like nothing. For an AI tool or a report, a missing answer should be `NULL`.

Turn every empty string in `color` and in `comment` into a real `NULL`. Leave everything else as it is: the other values, the `NULL` that is already in `color` of id 9, and all 9 rows.

Hint: `NULLIF(color, '')` gives `NULL` when `color` is an empty string, and the value otherwise.
