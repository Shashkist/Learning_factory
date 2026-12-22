#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 three lines (Dune 412), 4 the constructor keeps the title and the
# pages (lines 2 and 3), 5 toString (line 1), 6 other books (every case, all lines), 7 private fields, 8 every book keeps its
# own values (two books at once). Items 7 and 8 run a small Probe program that reads the fields with reflection, so the
# names of the fields do not matter. Cases 2 to 4 are not in the checklist.
# The program runs once for all cases (lf-javacheck, as the student). Root cannot read the student's files (D45).
# The given Main.java (the same text as setup.sh writes). Every behaviour item is judged with it, never with the
# student's own copy; a student Main.java that differs (ignoring spaces and blank lines) is compared before any
# item-2 result is judged and fails item 2 with the changed-Main hint, whatever the run did.
GIVEN='public class Main {
    public static void main(String[] args) {
        Book book = new Book(args[0], Integer.parseInt(args[1]));
        java.lang.System.out.println(book);
        java.lang.System.out.println(book.getTitle());
        java.lang.System.out.println(book.getPages());
    }
}'
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/book/Book.java' </dev/null; then
  fail 1 "The file book/Book.java is missing in your home folder"
fi
echo "PASS 1"
MAINMSG="Main.java was changed: it differs from the given one, and the checks always run the given Main.java with your Book.java. Put Main.java back as it was and edit only Book.java. To get the original back, first copy your class outside the task folder (for example cp Book.java ~/), then press Restart task (it restores the given Main.java and a starter Book.java), then paste your class back"
mine=$(su student -s /bin/sh -c 'tr -d " \t\r\n" < /home/student/book/Main.java' </dev/null 2>/dev/null)
given=$(printf '%s' "$GIVEN" | sed 's/java\.lang\.System/System/g' | tr -d ' \t\r\n')
out=$(printf '%s\n' "$GIVEN" | su student -s /bin/sh -c 'd=$(mktemp -d) && f=$(mktemp) && cp /home/student/book/Book.java "$d" && cat > "$d/Main.java" && printf "%s\n" "Dune 412" "Hobbit 95" "Ab 7" "Ulysses 730" > "$f" && lf-javacheck "$d" Main "$f"; rm -rf "$d" "$f"')
[ "$mine" = "$given" ] || fail 2 "$MAINMSG"
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Your code does not compile (line ${rest%% *}): ${rest#* }. The check compiles only your class file and the given Main.java"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (124|137|T)( |$)'; then
  fail 2 "Your program never finished. Look for a loop that does not end, and run it with a book, for example java Main Dune 412"
fi
if printf '%s\n' "$out" | grep -Eq '^X 1 1( |$)'; then
  fail 2 "Your program stopped with an error on java Main Dune 412. Run it yourself and read the first line of the error message"
fi
echo "PASS 2"
res() { printf '%s\n' "$out" | sed -n "s/^X $1 0 *//p" | head -1; }
line() { res "$1" | cut -d'|' -f"$2"; }
shown() {
  l=$(printf '%s\n' "$out" | grep -E "^X $1( |\$)" | head -1)
  case "$l" in
    "X $1 0") echo "it printed nothing" ;;
    "X $1 0 "*) echo "it printed $(printf '%s' "${l#X $1 0 }" | cut -c1-60 | sed 's/|/, /g')" ;;
    *) echo "it stopped with an error" ;;
  esac
}
r=$(res 1)
if [ -z "$r" ]; then
  fail 3 "Main Dune 412 printed nothing. The given Main.java prints three lines: the book, its title and its pages."
fi
count=$(( $(printf '%s' "$r" | tr -cd '|' | wc -c) + 1 ))
[ "$count" = 3 ] || fail 3 "Main Dune 412 should print three lines, but it printed $count: $(shown 1). Main.java asks the book for three lines, so Book.java itself must never print, it only returns values."
echo "PASS 3"
t=$(line 1 2)
p=$(line 1 3)
if [ "$t" != Dune ] || [ "$p" != 412 ]; then
  if [ "$t" = null ] || [ "$p" = 0 ]; then
    fail 4 "Main Dune 412 should print Dune on line 2 and 412 on line 3, but $(shown 1). The book kept nothing, or kept only part of it. In the constructor a bare title or pages is the parameter, so copy each parameter into its field with this. in front of the field, and make the getters return the fields"
  fi
  fail 4 "Main Dune 412 should print Dune on line 2 and 412 on line 3, but $(shown 1). Check each getter: getTitle has to return the title and getPages has to return the pages, each from its own field"
fi
echo "PASS 4"
t=$(line 1 1)
if [ "$t" != "Dune (412 pages)" ]; then
  case "$t" in
    *@*) fail 5 "Main Dune 412 should print Dune (412 pages) on line 1, but $(shown 1). Line 1 is println(book): when a class has no toString, Java prints the name of the class and a code. Write a toString in Book that returns the text you want" ;;
  esac
  fail 5 "Main Dune 412 should print Dune (412 pages) on line 1, but $(shown 1). Build the text in toString from the title and the pages, and look at every letter: the space before the bracket, the capital and small letters, and the word pages"
fi
echo "PASS 5"
n=1
set -- "Dune 412" "Hobbit 95" "Ab 7" "Ulysses 730"
for c in "$@"; do
  want="${c% *} (${c#* } pages)|${c% *}|${c#* }"
  if [ "$(res $n)" != "$want" ]; then
    fail 6 "Main $c should print $(printf '%s' "$want" | sed 's/|/, /g'), but $(shown $n). It has to work for any book, so use the fields of the book in toString and in the getters, and no fixed titles or numbers in the code. The pages are printed as they are: no zeros in front, and no digits added or cut"
  fi
  n=$((n + 1))
done
echo "PASS 6"
probe='import java.lang.reflect.Field;
import java.lang.reflect.Modifier;

public class Probe {
    public static void main(String[] args) {
        StringBuilder open = new StringBuilder();
        for (Field f : Book.class.getDeclaredFields()) {
            int m = f.getModifiers();
            if (!Modifier.isPrivate(m) && !(Modifier.isStatic(m) && Modifier.isFinal(m))) {
                open.append(f.getName()).append(" ");
            }
        }
        java.lang.System.out.println("open:" + open);
        Book a = new Book("A", 1);
        Book b = new Book("B", 2);
        java.lang.System.out.println(a.getTitle() + a.getPages() + b.getTitle() + b.getPages());
    }
}'
pout=$(printf '%s\n' "$probe" | su student -s /bin/sh -c 'd=$(mktemp -d) && f=$(mktemp) && cp /home/student/book/Book.java "$d" && cat > "$d/Probe.java" && echo x > "$f" && lf-javacheck "$d" Probe "$f"; rm -rf "$d" "$f"')
pres=$(printf '%s\n' "$pout" | sed -n 's/^X 1 0 *//p' | head -1)
opened=$(printf '%s' "$pres" | cut -d'|' -f1)
if [ "$opened" != "open:" ]; then
  names=$(printf '%s' "$opened" | sed 's/^open: *//; s/ *$//; s/ /, /g')
  [ -n "$names" ] || names="a field"
  fail 7 "These fields are not private: $names. Write private in front of each field, so that only the class itself can change it and other code has to go through the getters"
fi
echo "PASS 7"
[ "$(printf '%s' "$pres" | cut -d'|' -f2)" = "A1B2" ] || fail 8 "Two books made one after the other (A with 1 page, B with 2 pages) did not keep their own values. Each book needs its own title and pages, so the fields must not be static: a static field is one box shared by all the books"
echo "PASS 8"
exit 0
