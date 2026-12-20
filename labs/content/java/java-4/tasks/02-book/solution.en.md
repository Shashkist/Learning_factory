# Solution

```java
public class Book {
    private String title;
    private int pages;

    public Book(String title, int pages) {
        this.title = title;
        this.pages = pages;
    }

    public String getTitle() { return title; }
    public int getPages() { return pages; }

    @Override
    public String toString() {
        return title + " (" + pages + " pages)";
    }
}
```

## Why it works

The two fields are the labelled boxes that every book carries. They are `private`, so code outside the class cannot change them: `Main` has to ask through `getTitle()` and `getPages()`, and those only return what is stored. This is encapsulation, a glass box with a front desk.

The constructor runs once, when `Main` writes `new Book(args[0], Integer.parseInt(args[1]))`. Its parameters have the same names as the fields, so inside it a bare `title` means the parameter. The line `this.title = title;` says "copy the parameter into my own field", and the same for the pages. Without `this.` the parameter would be copied into itself and the fields would stay `null` and `0`, so the book would print `null (0 pages)` with no error.

`println(book)` does not know how to show a `Book`, so it calls `toString()`. Ours builds the text from the fields: the title, a space, a bracket, the pages, a space and the word `pages`. Because it reads the fields and not fixed words, it works for any book, a short one like `Ab 7` as well as `Dune 412`. The pages are joined as they are, so 7 stays `7` and does not become `007`. Each book has its own title and pages because the fields are not `static`: two books never overwrite each other.
