#!/bin/sh
# Resets ~/book to the given Main.java and the starter Book.java; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/book && mkdir -p /home/student/book && cat > /home/student/book/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        Book book = new Book(args[0], Integer.parseInt(args[1]));
        System.out.println(book);
        System.out.println(book.getTitle());
        System.out.println(book.getPages());
    }
}
EOF
su student -s /bin/sh -c 'cat > /home/student/book/Book.java' <<'EOF'
public class Book {
    // TODO: add two private fields, one for the title and one for the pages

    public Book(String title, int pages) {
        // TODO: keep the title and the pages in the fields (the parameters have the same names, so use this.)
    }

    public String getTitle() {
        return null; // TODO: return the title
    }

    public int getPages() {
        return 0; // TODO: return the pages
    }

    // TODO: add toString, so that println(book) shows the title and the pages
}
EOF
exit $?
