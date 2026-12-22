#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/book
cat > ~/book/Book.java <<'EOF'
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
EOF
